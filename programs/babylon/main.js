// The scene in Babylon.js, on its WebGPU engine. It posts its results and pictures to run.py's server.
import { fail, getCamera, getPoseOffset, measure, params, readScene } from '../web.js';
const B = window.BABYLON;

async function run() {
	const s = await readScene();
	const canvas = document.getElementById('canvas');
	canvas.width = s.width; canvas.height = s.height;
	const engine = new B.WebGPUEngine(canvas, { antialias: false, powerPreference: 'high-performance', adaptToDeviceRatio: false, enableAllFeatures: true });
	await engine.initAsync();
	engine.compatibilityMode = !params.has('bundles');	// its docs' fast path: render bundles, when no draw changes its state
	const scene = new B.Scene(engine);
	scene.useRightHandedSystem = true;
	scene.skipPointerMovePicking = true;
	const anisotropy = Number(params.get('anisotropy') || 1);
	const walks = [];
	if (s.characters) {
		const container = await B.LoadAssetContainerAsync('/' + s.model, scene);
		for (const [i, place] of s.characters.entries()) {
			const copy = container.instantiateModelsToScene((name) => name + i, false);
			const root = new B.TransformNode('character' + i, scene);
			root.position.fromArray(place);
			for (const node of copy.rootNodes) node.parent = root;
			walks.push(copy.animationGroups[0]);
		}
		for (const walk of walks) walk.start(true);
	} else await B.AppendSceneAsync('/' + s.model, scene);
	for (const texture of scene.textures) texture.anisotropicFilteringLevel = anisotropy;

	const hdr = new B.HDRCubeTexture('/' + s.environment, scene, 512, false, true, false, true);
	await new Promise((r) => hdr.onLoadObservable.addOnce(r));
	hdr.rotationY = Number(params.get('turn') || 90) * Math.PI / 180;
	scene.environmentTexture = hdr;
	scene.environmentIntensity = s.environmentIntensity;
	const sky = scene.createDefaultSkybox(hdr, true, s.far * 0.9, 0, false);
	sky.isPickable = false;
	sky.material.reflectionTexture.rotationY = hdr.rotationY;	// a copy of the texture, made without its turn

	const camera = new B.TargetCamera('camera', B.Vector3.Zero(), scene);
	camera.fov = s.fovY * Math.PI / 180; camera.minZ = s.near; camera.maxZ = s.far;
	const sun = new B.DirectionalLight('sun', B.Vector3.FromArray(s.sun.direction).normalize(), scene);
	sun.diffuse = sun.specular = B.Color3.FromArray(s.sun.color);
	sun.intensity = s.sun.intensity;	// Babylon's PBR leaves the 1 / pi of the diffuse term to the light, as three.js does
	const meshes = scene.meshes.filter((m) => m !== sky && m.getTotalVertices() > 0);
	if (s.shadow.cascades > 0) {
		const shadows = new B.CascadedShadowGenerator(s.shadow.size, sun);
		shadows.numCascades = s.shadow.cascades;
		shadows.lambda = 0.7;
		shadows.shadowMaxZ = s.shadow.distance;
		shadows.stabilizeCascades = false;
		shadows.autoCalcDepthBounds = false;
		shadows.filter = B.ShadowGenerator.FILTER_PCF;
		shadows.filteringQuality = B.ShadowGenerator.QUALITY_MEDIUM;	// 3 x 3
		shadows.transparencyShadow = true;
		for (const m of meshes) { shadows.addShadowCaster(m, false); if (!m.isAnInstance) m.receiveShadows = true; }
	}
	if (s.lights) {
		const lights = s.lights.map((l, i) => {
			const light = new B.PointLight('light' + i, B.Vector3.FromArray(l.position), scene);
			light.diffuse = light.specular = B.Color3.FromArray(l.color);
			light.intensityMode = B.Light.INTENSITYMODE_LUMINOUSINTENSITY;
			light.intensity = l.intensity; light.range = l.range;
			return light;
		});
		new B.ClusteredLightContainer('lights', lights, scene);
	}
	const image = scene.imageProcessingConfiguration;
	image.toneMappingEnabled = true;
	image.toneMappingType = B.ImageProcessingConfiguration.TONEMAPPING_ACES;	// it has no AgX
	image.exposure = 1; image.contrast = 1;
	// The scene stands still: its docs' advice for one.
	if (!s.characters) for (const m of meshes) { m.freezeWorldMatrix(); m.doNotSyncBoundingInfo = true; }
	for (const m of scene.materials) m.freeze();
	await scene.whenReadyAsync(true);

	// Its docs' fast path for a scene that stands still: the draws of a frame are recorded once and replayed. It draws what is out of view
	// too, so only for the scenes of many objects: in the 64 halls it was slower, and in the small scenes it gained nothing.
	if (!s.characters && !s.copies && meshes.length > 900 && !params.has('nosnapshot')) {
		for (const m of meshes) m.alwaysSelectAsActiveMesh = true;
		new B.SnapshotRenderingHelper(scene).enableSnapshotRendering();
	}

	const eye = new B.Vector3(), target = new B.Vector3();
	await measure(s, engine._device, canvas, (t, seconds) => {
		// goToFrame evaluates the group's animations at once, as its own clock would.
		for (const [i, walk] of walks.entries()) walk.goToFrame(walk.from + ((seconds + getPoseOffset(i)) * 60) % (walk.to - walk.from));
		const key = getCamera(s, t);
		camera.position.copyFrom(B.Vector3.FromArrayToRef(key.eye, 0, eye) || eye);
		camera.setTarget(B.Vector3.FromArrayToRef(key.target, 0, target) || target);
		engine.beginFrame();
		scene.render();
		engine.endFrame();
	}, () => ({ engine: 'Babylon.js', version: B.Engine.Version + ' (WebGPU)', note: `${scene.getActiveMeshes().length} active meshes` }));
}
run().catch(fail);
