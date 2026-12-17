import * as THREE from 'three';

// Deterministic tiling finishes, generated once per train/bus rather than per frame.
// Procedural approximations, not scans of the operator's upholstery.
export function makeSsbSurfaceTexture(kind: 'fabric' | 'floor'): THREE.DataTexture {
  const size = 64;
  const pixels = new Uint8Array(size * size * 4);
  let seed = 812;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      const noise = seed >>> 24;
      const weave = (x + y) % 2 === 0 ? 4 : -4;
      const fleck = kind === 'fabric' && x % 13 < 2 && y % 17 < 5;
      const base = kind === 'floor' ? [104, 109, 109] : fleck ? [126, 145, 157] : [54, 83, 105];
      const variation = kind === 'floor' ? (noise > 225 ? 24 : noise < 30 ? -20 : 0) : weave;
      const index = (y * size + x) * 4;
      for (let channel = 0; channel < 3; channel++) pixels[index + channel] = base[channel] + variation;
      pixels[index + 3] = 255;
    }
  }
  const texture = new THREE.DataTexture(pixels, size, size);
  texture.name = `SSB ${kind} finish`;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.repeat.set(kind === 'floor' ? 3 : 2, kind === 'floor' ? 22 : 3);
  texture.needsUpdate = true;
  return texture;
}

/** Small deterministic grain shared by the Stuttgart funicular's teak panels. */
export function makeTeakSurfaceTexture(): THREE.DataTexture {
  const width = 128;
  const height = 64;
  const pixels = new Uint8Array(width * height * 4);
  let seed = 1929;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      const grain = Math.sin(y * 0.53 + Math.sin(x * 0.07) * 1.7) * 10;
      const variation = grain + ((seed >>> 28) - 8) * 0.55;
      const index = (y * width + x) * 4;
      pixels[index] = 132 + variation;
      pixels[index + 1] = 85 + variation * 0.72;
      pixels[index + 2] = 47 + variation * 0.48;
      pixels[index + 3] = 255;
    }
  }
  const texture = new THREE.DataTexture(pixels, width, height);
  texture.name = 'Stuttgart funicular teak grain';
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export function projectFabricUvs(geometry: THREE.BufferGeometry): void {
  if (geometry.hasAttribute('uv')) return;
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const uv = new Float32Array(position.count * 2);
  for (let i = 0; i < position.count; i++) {
    uv[2 * i] = position.getX(i) * 4;
    uv[2 * i + 1] = (Math.abs(normal.getY(i)) > Math.abs(normal.getZ(i))
      ? position.getZ(i) : position.getY(i)) * 4;
  }
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

export function makeSBahnSeatFabricTexture(): THREE.DataTexture {
  const size = 24;
  const pixels = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const index = (y * size + x) * 4;
      const brightDot = (x === 4 || x === 16) && (y === 4 || y === 16);
      const smallDot = (x === 10 || x === 22) && (y === 10 || y === 22);
      const weave = (x + y) % 5 === 0;
      pixels[index] = brightDot ? 150 : smallDot ? 110 : weave ? 76 : 255;
      pixels[index + 1] = brightDot ? 232 : smallDot ? 186 : weave ? 100 : 255;
      pixels[index + 2] = brightDot ? 255 : smallDot ? 246 : weave ? 128 : 255;
      pixels[index + 3] = 255;
    }
  }
  const texture = new THREE.DataTexture(pixels, size, size, THREE.RGBAFormat);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(5, 7);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}
