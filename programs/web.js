// What the web programs share: the scene file, the camera's path, the pacing and the results.
export const post = (name, body) => fetch('/post/' + name, { method: 'POST', body });
export const params = new URLSearchParams(location.search);
export const readScene = async () => (await fetch('/' + params.get('scene'))).json();

const mix = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f);
// Straight lines between the keys, each taking the same share of t's 0 to 1.
export function getCamera(s, t) {
	const at = t * (s.camera.length - 1), i = Math.min(Math.floor(at), s.camera.length - 2), f = at - i;
	return { eye: mix(s.camera[i].eye, s.camera[i + 1].eye, f), target: mix(s.camera[i].target, s.camera[i + 1].target, f) };
}

// Where in its walk a character starts, in seconds. A frame is 1/60 s, so every engine shows the same poses.
export const getPoseOffset = (character) => character * 0.137;

// Draws the warm-up, the measured frames and the pictures, and posts the results. draw(t, seconds) submits one frame. At most two
// frames wait for the GPU, as in RASM, and no requestAnimationFrame, so the display's rate is no limit.
export async function measure(s, device, canvas, draw, about) {
	const waiting = [];
	let cpu = 0;
	const frame = async (t, seconds = 0) => {
		const begin = performance.now();
		draw(t, seconds);
		cpu += performance.now() - begin;
		waiting.push(device.queue.onSubmittedWorkDone());
		if (waiting.length >= 2) await waiting.shift();
	};
	const drain = async () => { while (waiting.length) await waiting.shift(); };
	await frame(0);
	await drain();
	const loadMs = performance.now();	// since the page was opened
	for (let i = 0; i < s.warmupFrames; ++i) await frame(0);
	await drain();
	cpu = 0;
	const wall = performance.now();
	for (let i = 0; i < s.frames; ++i) await frame(i / (s.frames - 1), i / 60);
	await drain();
	const wallMs = performance.now() - wall, mainMs = cpu;
	await post('result.json', JSON.stringify({ ...about(), frames: s.frames, gpuMs: [], wallMsPerFrame: wallMs / s.frames, processCpuMsPerFrame: null, threadCpuMsPerFrame: mainMs / s.frames, loadMs }));
	for (let p = 0; p < s.pictures.length; ++p) {
		for (let i = 0; i < 10; ++i) await frame(s.pictures[p]);
		await drain();
		draw(s.pictures[p], 0);
		await post(`picture${p}.png`, await new Promise((r) => canvas.toBlob(r, 'image/png')));
	}
	await post('done', '');
}
export const fail = (e) => post('error', String(e && e.stack || e));
