import type * as THREE from 'three';

const downloads = new Map<string, Promise<ArrayBuffer>>();

/** `keepBytes: false` frees the file after parsing, for large models that are shown once. */
export async function loadGltfModel(path: string, { keepBytes = true } = {}): Promise<THREE.Group> {
  let download = downloads.get(path);
  if (!download) {
    download = (async () => {
      const response = await fetch(path);
      if (!response.ok || !response.body) throw new Error(`Model asset unavailable: ${path}`);
      const stream = response.headers.get('content-encoding') === 'gzip'
        ? response.body : response.body.pipeThrough(new DecompressionStream('gzip'));
      return new Response(stream).arrayBuffer();
    })().catch((error: unknown) => {
      downloads.delete(path);
      throw error;
    });
    downloads.set(path, download);
  }
  const [{ GLTFLoader }, bytes] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), download]);
  if (!keepBytes) downloads.delete(path);
  const { scene } = await new GLTFLoader().parseAsync(bytes, '');
  return scene;
}
