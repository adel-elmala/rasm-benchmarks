// The scan in Potree: every point in view, none left out by its budget or by the size of a node on the screen.
import { fail, getCamera, measure, params, readScene } from '../web.js';

async function main() {
	const s = await readScene();
	const budget = Number(params.get('budget') || 20e6), minNode = Number(params.get('minNode') || 0);
	const viewer = new Potree.Viewer(document.getElementById('potree_render_area'));
	viewer.renderer.setAnimationLoop(null);
	viewer.setEDLEnabled(false);
	viewer.setBackground('black');
	viewer.setFOV(s.fovY);
	viewer.setPointBudget(budget);
	viewer.setMinNodeSize(minNode);
	Potree.maxNodesLoading = 16;
	const cloud = await new Promise((done) => Potree.loadPointCloud(new URL('/' + s.points, location).href, 'scan', (e) => done(e.pointcloud)));
	viewer.scene.addPointCloud(cloud);
	Object.assign(cloud.material, { size: s.pointSize, pointSizeType: Potree.PointSizeType.FIXED, shape: Potree.PointShape.SQUARE, activeAttributeName: 'rgba' });

	// WebGL 1 has no fence. A timer query's result is there once the GPU has done the frame, so it is both the fence and the GPU's time.
	const gl = viewer.renderer.getContext(), timers = gl.getExtension('EXT_disjoint_timer_query');
	if (!timers) throw new Error('no EXT_disjoint_timer_query');
	const channel = new MessageChannel(), gpuMs = [];
	const turn = () => new Promise((done) => { channel.port1.onmessage = done; channel.port2.postMessage(0); });
	let query;
	const device = { queue: { onSubmittedWorkDone() {
		const q = query;
		return { then(done) { (async () => {
			while (!timers.getQueryObjectEXT(q, timers.QUERY_RESULT_AVAILABLE_EXT)) await turn();
			gpuMs.push(timers.getQueryObjectEXT(q, timers.QUERY_RESULT_EXT) / 1e6);
			timers.deleteQueryEXT(q);
			done();
		})(); } };
	} } };

	let milliseconds = 0;
	// RASM's east, up and south are the scan's x, z and -y.
	const toScan = (p) => [s.center[0] + p[0], s.center[1] - p[2], s.center[2] + p[1]];
	const draw = (t) => {
		const key = getCamera(s, t);
		viewer.scene.view.setView(toScan(key.eye), toScan(key.target));
		query = timers.createQueryEXT();
		timers.beginQueryEXT(timers.TIME_ELAPSED_EXT, query);
		viewer.update(1 / 60, milliseconds += 1000 / 60);
		viewer.render();
		timers.endQueryEXT(timers.TIME_ELAPSED_EXT);
		gl.flush();
		Potree.framenumber++;
	};
	// Every node along the camera's path is loaded before the run: a node loads when a frame wants it.
	for (const t of [0, 0.25, 0.5, 0.75, 1, 0]) {
		let still = 0, last = -1;
		while (still < 30) {
			draw(t);
			await device.queue.onSubmittedWorkDone();
			await new Promise((done) => setTimeout(done, 10));
			const points = Potree.numVisiblePoints ?? cloud.numVisiblePoints;
			still = Potree.numNodesLoading === 0 && points === last ? still + 1 : 0;
			last = points;
		}
	}
	const visible = cloud.visibleNodes.reduce((sum, node) => sum + node.getNumPoints(), 0);
	await measure(s, device, viewer.renderer.domElement, draw, () => ({ engine: 'Potree', version: '1.8.2 (WebGL, Chrome)', gpuTimer: gpuMs.slice(-s.frames), note: `${visible} points in ${cloud.visibleNodes.length} nodes at the path's start` }));
}
main().catch(fail);
