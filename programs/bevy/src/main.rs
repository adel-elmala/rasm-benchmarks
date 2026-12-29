//! The scene in Bevy: bevy_bench <root> <scene.json> <out folder>
//! No window: a runner of its own updates the app frame by frame, and the camera draws into an image.
use bevy::{
    app::{AppExit, PluginsState},
    asset::{RenderAssetUsages, UnapprovedPathMode},
    camera::{Exposure, Hdr, RenderTarget},
    core_pipeline::tonemapping::{DebandDither, Tonemapping},
    gltf::{GltfLoaderSettings, GltfPlugin},
    image::{ImageFilterMode, ImageSamplerDescriptor},
    light::{CascadeShadowConfigBuilder, DirectionalLightShadowMap, GeneratedEnvironmentMapLight, Skybox},
    prelude::*,
    render::{
        Render, RenderApp, RenderPlugin, RenderSystems,
        render_resource::{Extent3d, PollType, TextureDimension, TextureFormat, TextureUsages, TextureViewDescriptor, TextureViewDimension},
        renderer::{RenderDevice, RenderQueue},
        view::screenshot::{Captured, Screenshot, save_to_disk},
    },
    window::ExitCondition,
    winit::WinitPlugin,
};
use serde_json::{Value, json};
use std::{collections::VecDeque, time::Instant};

/// Degrees that turn the environment. 0 has it where the other engines have it.
const ENVIRONMENT_TURN: f32 = 0.0;
const CUBE_SIZE: u32 = 512;

#[derive(Resource)]
struct Bench {
    root: String,
    out: String,
    json: Value,
}

#[derive(Resource)]
struct Loading(Handle<WorldAsset>);

#[derive(Resource)]
struct Target(Handle<Image>);

#[derive(Component)]
struct Eye;

#[derive(Component)]
struct Character(usize);

/// Where in its walk a character is at time 0, in seconds.
#[derive(Component)]
struct Offset(f32);

#[derive(Resource)]
struct Walk(Handle<AnimationGraph>, AnimationNodeIndex);

fn number(v: &Value) -> f32 {
    v.as_f64().unwrap() as f32
}

fn vec3(v: &Value) -> Vec3 {
    Vec3::new(number(&v[0]), number(&v[1]), number(&v[2]))
}

/// Straight lines between the keys, each taking the same share of t's 0 to 1.
fn camera_transform(json: &Value, t: f32) -> Transform {
    let keys = json["camera"].as_array().unwrap();
    let at = t * (keys.len() - 1) as f32;
    let i = (at as usize).min(keys.len() - 2);
    let f = at - i as f32;
    let mix = |name: &str| vec3(&keys[i][name]).lerp(vec3(&keys[i + 1][name]), f);
    Transform::from_translation(mix("eye")).looking_at(mix("target"), Vec3::Y)
}

fn cpu_ms(clock: libc::clockid_t) -> f64 {
    let mut t = libc::timespec { tv_sec: 0, tv_nsec: 0 };
    unsafe { libc::clock_gettime(clock, &mut t) };
    t.tv_sec as f64 * 1e3 + t.tv_nsec as f64 * 1e-6
}

/// The HDR image as a cube, which Bevy's sky and light take. Faces: +x, -x, +y, -y, +z, -z.
/// A cube map is left-handed: Bevy turns the z of a direction around before it reads one, so z is turned here too.
fn make_cube(equirect: &Image) -> Image {
    let (width, height) = (equirect.width(), equirect.height());
    let data: &[f32] = bytemuck::cast_slice(equirect.data.as_ref().unwrap());
    let mut faces = Vec::with_capacity((CUBE_SIZE * CUBE_SIZE * 6 * 4) as usize);
    for face in 0..6 {
        for y in 0..CUBE_SIZE {
            for x in 0..CUBE_SIZE {
                let u = 2.0 * (x as f32 + 0.5) / CUBE_SIZE as f32 - 1.0;
                let v = 1.0 - 2.0 * (y as f32 + 0.5) / CUBE_SIZE as f32;
                let d = match face {
                    0 => Vec3::new(1.0, v, -u),
                    1 => Vec3::new(-1.0, v, u),
                    2 => Vec3::new(u, 1.0, -v),
                    3 => Vec3::new(u, -1.0, v),
                    4 => Vec3::new(u, v, 1.0),
                    _ => Vec3::new(-u, v, -1.0),
                }
                .normalize();
                let px = (((-d.z).atan2(d.x) / std::f32::consts::TAU + 0.5) * width as f32) as u32 % width;
                let py = ((d.y.clamp(-1.0, 1.0).acos() / std::f32::consts::PI * height as f32) as u32).min(height - 1);
                let at = ((py * width + px) * 4) as usize;
                faces.extend([data[at], data[at + 1], data[at + 2], 1.0].map(half::f16::from_f32));
            }
        }
    }
    let mut cube = Image::new(
        Extent3d { width: CUBE_SIZE, height: CUBE_SIZE, depth_or_array_layers: 6 },
        TextureDimension::D2,
        bytemuck::cast_slice(&faces).to_vec(),
        TextureFormat::Rgba16Float,
        RenderAssetUsages::RENDER_WORLD,
    );
    cube.texture_view_descriptor = Some(TextureViewDescriptor { dimension: Some(TextureViewDimension::Cube), ..default() });
    cube
}

fn setup(mut commands: Commands, bench: Res<Bench>, assets: Res<AssetServer>, mut images: ResMut<Assets<Image>>, mut graphs: ResMut<Assets<AnimationGraph>>) {
    let s = &bench.json;
    let sampler = ImageSamplerDescriptor {
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Linear,
        anisotropy_clamp: 8,
        ..default()
    };
    let scene = assets
        .load_builder()
        .with_settings(move |settings: &mut GltfLoaderSettings| settings.default_sampler = Some(sampler.clone()))
        .load(GltfAssetLabel::Scene(0).from_asset(format!("{}/{}", bench.root, s["model"].as_str().unwrap())));
    commands.insert_resource(Loading(scene.clone()));
    if let Some(places) = s["characters"].as_array() {
        for (i, place) in places.iter().enumerate() {
            commands.spawn((WorldAssetRoot(scene.clone()), Transform::from_translation(vec3(place)), Character(i)));
        }
        let clip = assets.load(GltfAssetLabel::Animation(0).from_asset(format!("{}/{}", bench.root, s["model"].as_str().unwrap())));
        let (graph, node) = AnimationGraph::from_clip(clip);
        commands.insert_resource(Walk(graphs.add(graph), node));
    } else {
        commands.spawn(WorldAssetRoot(scene));
    }
    for l in s["lights"].as_array().unwrap_or(&Vec::new()) {
        let color = vec3(&l["color"]);
        commands.spawn((
            PointLight { color: Color::linear_rgb(color.x, color.y, color.z), intensity: number(&l["intensity"]) * 4.0 * std::f32::consts::PI, range: number(&l["range"]), ..default() },
            Transform::from_translation(vec3(&l["position"])),
        ));
    }

    let bytes = std::fs::read(format!("{}/{}", bench.root, s["environment"].as_str().unwrap())).unwrap();
    let hdr = image::load_from_memory(&bytes).unwrap().into_rgba32f();
    let equirect = Image::new(
        Extent3d { width: hdr.width(), height: hdr.height(), depth_or_array_layers: 1 },
        TextureDimension::D2,
        bytemuck::cast_slice(hdr.as_raw()).to_vec(),
        TextureFormat::Rgba32Float,
        RenderAssetUsages::MAIN_WORLD,
    );
    let cube = images.add(make_cube(&equirect));

    let (width, height) = (s["width"].as_u64().unwrap() as u32, s["height"].as_u64().unwrap() as u32);
    let mut target = Image::new_target_texture(width, height, TextureFormat::Rgba8UnormSrgb, None);
    target.texture_descriptor.usage |= TextureUsages::COPY_SRC;
    let target = images.add(target);
    commands.insert_resource(Target(target.clone()));

    let turn = Quat::from_rotation_y(std::env::args().nth(4).and_then(|a| a.parse().ok()).unwrap_or(ENVIRONMENT_TURN).to_radians());
    let intensity = number(&s["environmentIntensity"]);
    let mut view = commands.spawn((
        Eye,
        Camera3d::default(),
        Hdr,
        RenderTarget::Image(target.into()),
        Projection::Perspective(PerspectiveProjection {
            fov: number(&s["fovY"]).to_radians(),
            near: number(&s["near"]),
            far: number(&s["far"]),
            aspect_ratio: width as f32 / height as f32,
            ..default()
        }),
        // 1 / (1.2 * 2^ev100) is 1: light values reach the tone mapper as they are.
        Exposure { ev100: -(1.2f32.log2()) },
        Tonemapping::AgX,
        DebandDither::Disabled,
        Msaa::Off,
        Skybox { image: Some(cube.clone()), brightness: intensity, rotation: turn },
        GeneratedEnvironmentMapLight { environment_map: cube, intensity, rotation: turn, ..default() },
        camera_transform(s, 0.0),
    ));
    // Off by default: what is behind something else is not drawn. It needs a depth prepass.
    if std::env::args().any(|a| a == "--occlusion") {
        view.insert((bevy::core_pipeline::prepass::DepthPrepass, bevy::render::occlusion_culling::OcclusionCulling));
    }

    let cascades = s["shadow"]["cascades"].as_u64().unwrap() as usize;
    let (near, distance) = (number(&s["near"]), number(&s["shadow"]["distance"]));
    let color = vec3(&s["sun"]["color"]);
    let direction = vec3(&s["sun"]["direction"]).normalize();
    commands.spawn((
        DirectionalLight {
            color: Color::linear_rgb(color.x, color.y, color.z),
            illuminance: number(&s["sun"]["intensity"]),
            shadow_maps_enabled: cascades > 0,
            ..default()
        },
        CascadeShadowConfigBuilder {
            num_cascades: cascades.max(1),
            minimum_distance: near,
            maximum_distance: distance,
            // The first of the practical splits the others use: 0.7 logarithmic, 0.3 even.
            first_cascade_far_bound: 0.7 * near * (distance / near).powf(1.0 / cascades.max(1) as f32) + 0.3 * (near + (distance - near) / cascades.max(1) as f32),
            ..default()
        }
        .build(),
        Transform::default().looking_to(direction, if direction.y.abs() < 0.99 { Vec3::Y } else { Vec3::Z }),
    ));
}

/// Starts the walk of each character that has just been spawned.
fn start_walks(mut commands: Commands, walk: Option<Res<Walk>>, mut players: Query<(Entity, &mut AnimationPlayer), Added<AnimationPlayer>>, parents: Query<&ChildOf>, characters: Query<&Character>) {
    let Some(walk) = walk else { return };
    for (entity, mut player) in &mut players {
        let character = parents.iter_ancestors(entity).find_map(|e| characters.get(e).ok()).map_or(0, |c| c.0);
        player.play(walk.1).repeat().pause();
        commands.entity(entity).insert((AnimationGraphHandle(walk.0.clone()), Offset(character as f32 * 0.137)));
    }
}

/// Keeps the CPU at most two frames before the GPU, as in RASM. Without a window nothing else does.
fn pace(device: Res<RenderDevice>, queue: Res<RenderQueue>, mut waiting: Local<VecDeque<wgpu::SubmissionIndex>>) {
    waiting.push_back(queue.submit([]));
    if waiting.len() >= 2 {
        let _ = device.poll(PollType::Wait { submission_index: waiting.pop_front(), timeout: None });
    }
}

fn run(mut app: App) -> AppExit {
    while app.plugins_state() == PluginsState::Adding {
        bevy::tasks::tick_global_task_pools_on_main_thread();
    }
    app.finish();
    app.cleanup();
    let json = app.world().resource::<Bench>().json.clone();
    let out = app.world().resource::<Bench>().out.clone();
    let device = app.world().resource::<RenderDevice>().clone();
    let drain = || drop(device.poll(PollType::wait_indefinitely()));
    let mut length = None;
    let mut frame = |app: &mut App, t: f32, seconds: f32| {
        let transform = camera_transform(&json, t);
        let world = app.world_mut();
        for mut eye in world.query_filtered::<&mut Transform, With<Eye>>().iter_mut(world) {
            *eye = transform;
        }
        if let Some(walk) = world.get_resource::<Walk>().map(|w| w.1) {
            length = length.or_else(|| world.resource::<Assets<AnimationClip>>().iter().next().map(|(_, clip)| clip.duration()));
            for (mut player, offset) in world.query::<(&mut AnimationPlayer, &Offset)>().iter_mut(world) {
                if let (Some(active), Some(length)) = (player.animation_mut(walk), length) {
                    active.seek_to((seconds + offset.0) % length);
                }
            }
        }
        app.update();
    };
    loop {
        frame(&mut app, 0.0, 0.0);
        let world = app.world();
        if world.resource::<AssetServer>().is_loaded_with_dependencies(&world.resource::<Loading>().0) {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
    for _ in 0..4 {
        frame(&mut app, 0.0, 0.0); // spawned, extracted, drawn
    }
    drain();
    let load = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs_f64() * 1e3 - std::env::var("BENCH_START").unwrap().parse::<f64>().unwrap();
    for i in 0..json["warmupFrames"].as_u64().unwrap() {
        frame(&mut app, 0.0, 0.0);
        if i == 3 {
            // Bevy filters the environment again each frame while this component is there. The light it made stays.
            let world = app.world_mut();
            let eye = world.query_filtered::<Entity, With<Eye>>().single(world).unwrap();
            world.entity_mut(eye).remove::<GeneratedEnvironmentMapLight>();
        }
    }
    drain();
    let frames = json["frames"].as_u64().unwrap();
    let (cpu, thread, wall) = (cpu_ms(libc::CLOCK_PROCESS_CPUTIME_ID), cpu_ms(libc::CLOCK_THREAD_CPUTIME_ID), Instant::now());
    for i in 0..frames {
        frame(&mut app, i as f32 / (frames - 1) as f32, i as f32 / 60.0);
    }
    drain();
    let wall = wall.elapsed().as_secs_f64() * 1e3;
    let (cpu, thread) = (cpu_ms(libc::CLOCK_PROCESS_CPUTIME_ID) - cpu, cpu_ms(libc::CLOCK_THREAD_CPUTIME_ID) - thread);
    let meshes = app.world_mut().query::<&Mesh3d>().iter(app.world()).count();
    let result = json!({"engine": "Bevy", "version": "0.20.1 (wgpu, Metal)", "note": format!("{meshes} meshes"), "frames": frames, "gpuMs": [], "wallMsPerFrame": wall / frames as f64,
        "processCpuMsPerFrame": cpu / frames as f64, "threadCpuMsPerFrame": thread / frames as f64, "loadMs": load});
    std::fs::write(format!("{out}/result.json"), result.to_string()).unwrap();

    for (p, t) in json["pictures"].as_array().unwrap().iter().enumerate() {
        for _ in 0..10 {
            frame(&mut app, number(t), 0.0);
        }
        let target = app.world().resource::<Target>().0.clone();
        let shot = app.world_mut().spawn(Screenshot::image(target)).observe(save_to_disk(format!("{out}/picture{p}.png"))).id();
        for _ in 0..200 {
            frame(&mut app, number(t), 0.0);
            if app.world().get_entity(shot).map_or(true, |e| e.contains::<Captured>()) {
                break;
            }
        }
    }
    std::thread::sleep(std::time::Duration::from_millis(500)); // the last picture is written by a task
    AppExit::Success
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let json: Value = serde_json::from_str(&std::fs::read_to_string(&args[2]).unwrap()).unwrap();
    let size = json["shadow"]["size"].as_u64().unwrap() as usize;
    let mut app = App::new();
    app.insert_resource(Bench { root: args[1].clone(), out: args[3].clone(), json })
        .insert_resource(DirectionalLightShadowMap { size })
        .insert_resource(GlobalAmbientLight { brightness: 0.0, ..default() }) // its default adds a grey light
        .insert_resource(ClearColor(Color::BLACK))
        .add_plugins(
            DefaultPlugins
                .set(WindowPlugin { primary_window: None, exit_condition: ExitCondition::DontExit, ..default() })
                .set(AssetPlugin { file_path: "/".into(), unapproved_path_mode: UnapprovedPathMode::Allow, ..default() })
                .set(RenderPlugin { synchronous_pipeline_compilation: true, ..default() })
                .set(GltfPlugin::default())
                .disable::<WinitPlugin>(),
        )
        .add_systems(Startup, setup)
        .add_systems(Update, start_walks);
    app.sub_app_mut(RenderApp).add_systems(Render, pace.after(RenderSystems::Render));
    app.set_runner(run);
    app.run();
}
