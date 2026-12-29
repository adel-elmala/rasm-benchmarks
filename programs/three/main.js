// The scene in three.js, on its WebGPU renderer. It posts its results and pictures to run.py's server.
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { CSMShadowNode } from 'three/addons/csm/CSMShadowNode.js';
import { ClusteredLighting } from 'three/addons/lighting/ClusteredLighting.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import { fail, getCamera, getPoseOffset, measure, params, readScene } from '../web.js';

// Its docs' way to draw copies: an InstancedMesh for each mesh that several nodes use.
function getInstances(root) {
	root.updateMatrixWorld(true);
	const groups = new Map(), scene = new THREE.Group();
	root.traverse((o) => {
		if (!o.isMesh) return;
		const key = o.geometry.uuid + o.material.uuid;
		if (!groups.has(key)) groups.set(key, []);
		groups.get(key).push(o);
	});
	for (const copies of groups.values()) {
		const mesh = new THREE.InstancedMesh(copies[0].geometry, copies[0].material, copies.length);
		for (const [i, o] of copies.entries()) mesh.setMatrixAt(i, o.matrixWorld);
		scene.add(mesh);
	}
	return scene;
}

async function run() {
	THREE.Texture.DEFAULT_ANISOTROPY = Number(params.get('anisotropy') || 1);
	const s = await readScene();
	const renderer = new THREE.WebGPURenderer({ antialias: false, powerPreference: 'high-performance' });
	if (s.lights) renderer.lighting = new ClusteredLighting();	// its own answer to many lights; without it each pixel tries every light
	renderer.setPixelRatio(1);
	renderer.setSize(s.width, s.height);
	renderer.toneMapping = THREE.AgXToneMapping;
	renderer.toneMappingExposure = 1;
	renderer.shadowMap.enabled = true;
	renderer.shadowMap.type = THREE.PCFShadowMap;
	document.body.appendChild(renderer.domElement);
	await renderer.init();
	if (!renderer.backend.isWebGPUBackend) throw new Error('three.js fell back to WebGL');

	const scene = new THREE.Scene();
	const [gltf, hdr] = await Promise.all([new GLTFLoader().loadAsync('/' + s.model), new HDRLoader().loadAsync('/' + s.environment)]);
	const walks = [];
	let glass = false;	// r188 cannot draw what sees through glass from a bundle
	gltf.scene.traverse((o) => { if (o.isMesh && o.material.transmission > 0) glass = true; });
	if (s.characters) for (const [i, place] of s.characters.entries()) {
		const copy = clone(gltf.scene);
		copy.position.fromArray(place);
		scene.add(copy);
		const mixer = new THREE.AnimationMixer(copy);
		mixer.clipAction(gltf.animations[0]).play();
		walks.push([mixer, getPoseOffset(i)]);
	}
	else {
		// Not for the 64 halls: an InstancedMesh and a bundle draw what is out of view too, and a frame took 17 and 27 ms, in place of 13.
		const fast = !s.copies;
		const root = fast && !params.has('noinstances') ? getInstances(gltf.scene) : gltf.scene;
		// Its docs' answer to many objects that stand still: the browser keeps their commands.
		const group = fast && !glass && !params.has('nobundles') ? new THREE.BundleGroup() : new THREE.Group();
		group.add(root);
		scene.add(group);
	}
	scene.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
	hdr.mapping = THREE.EquirectangularReflectionMapping;
	scene.environment = hdr;
	scene.background = hdr;
	scene.environmentIntensity = scene.backgroundIntensity = s.environmentIntensity;

	const camera = new THREE.PerspectiveCamera(s.fovY, s.width / s.height, s.near, s.far);
	const sun = new THREE.DirectionalLight(new THREE.Color().setRGB(...s.sun.color), s.sun.intensity);
	sun.position.copy(new THREE.Vector3(...s.sun.direction).normalize()).multiplyScalar(-40);
	sun.castShadow = s.shadow.cascades > 0;
	sun.shadow.mapSize.set(s.shadow.size, s.shadow.size);
	sun.shadow.camera.near = 0.1;
	sun.shadow.camera.far = 200;
	sun.shadow.bias = -0.0005;
	sun.shadow.normalBias = 0.02;
	if (sun.castShadow) sun.shadow.shadowNode = new CSMShadowNode(sun, { cascades: s.shadow.cascades, maxFar: s.shadow.distance, mode: 'practical', lightMargin: 40 });
	scene.add(sun, sun.target);
	for (const l of s.lights || []) {
		const light = new THREE.PointLight(new THREE.Color().setRGB(...l.color), l.intensity, l.range);
		light.position.fromArray(l.position);
		scene.add(light);
	}

	if (!s.characters) { scene.updateMatrixWorld(true); scene.traverse((o) => { o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false; }); }	// its docs' advice for objects that stand still

	await measure(s, renderer.backend.device, renderer.domElement, (t, seconds) => {
		const key = getCamera(s, t);
		camera.position.fromArray(key.eye);
		camera.lookAt(...key.target);
		for (const [mixer, offset] of walks) mixer.setTime(seconds + offset);
		// Its animation loop counts the frames, at the display's rate. Without this a frame between two of the loop's draws no shadow map.
		renderer._nodes.nodeFrame.update();
		renderer.render(scene, camera);
	}, () => ({ engine: 'three.js', version: THREE.REVISION + ' (WebGPU, ' + navigator.userAgent.match(/Chrome\/[\d.]+/) + ')', note: `cascades ${s.shadow.cascades}, draws ${renderer.info.render.drawCalls}` }));
}
run().catch(fail);
