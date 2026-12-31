import * as THREE from 'three';

const ASPHALT_TILE_M = 16;
const PAVING_TILE_M = 4;

/** Surfaces shared by all streets of one owner, who also disposes them. */
export class RoadTextures {
  private asphaltMap?: THREE.Texture;
  private pavingMap?: THREE.Texture;

  get asphalt(): THREE.Texture { return this.asphaltMap ??= asphalt(); }
  get paving(): THREE.Texture { return this.pavingMap ??= paving(); }

  dispose(): void {
    this.asphaltMap?.dispose();
    this.pavingMap?.dispose();
  }
}

/**
 * Lays a texture flat over the world instead of along each street, so that overlapping
 * streets show the same picture and their joins stay invisible.
 */
export function layFlat(geometry: THREE.BufferGeometry): THREE.BufferGeometry {
  const position = geometry.getAttribute('position');
  const uv = new Float32Array(position.count * 2);
  for (let i = 0; i < position.count; i++) {
    uv[i * 2] = position.getX(i);
    uv[i * 2 + 1] = position.getZ(i);
  }
  return geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

function randomFrom(seed: number): () => number {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 2 ** 32;
  };
}

/** Soft blotches that repeat without a seam. */
function blotches(random: () => number, cells: number): (u: number, v: number) => number {
  const values = Array.from({ length: cells * cells }, random);
  return (u, v) => {
    const x = u * cells, y = v * cells, ix = Math.floor(x), iy = Math.floor(y);
    const fx = THREE.MathUtils.smoothstep(x - ix, 0, 1), fy = THREE.MathUtils.smoothstep(y - iy, 0, 1);
    const at = (cx: number, cy: number) => values[(cy % cells) * cells + cx % cells];
    return THREE.MathUtils.lerp(THREE.MathUtils.lerp(at(ix, iy), at(ix + 1, iy), fx), THREE.MathUtils.lerp(at(ix, iy + 1), at(ix + 1, iy + 1), fx), fy) - 0.5;
  };
}

function texture(size: number, tileM: number, shade: (x: number, y: number) => number, draw?: (ctx: CanvasRenderingContext2D) => void): THREE.Texture {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  const image = ctx.createImageData(size, size);
  for (let i = 0; i < size * size; i++) {
    const value = shade(i % size, Math.floor(i / size));
    image.data[i * 4] = image.data[i * 4 + 1] = value;
    image.data[i * 4 + 2] = value - 2;
    image.data[i * 4 + 3] = 255;
  }
  ctx.putImageData(image, 0, 0);
  draw?.(ctx);
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.setScalar(1 / tileM);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}

function asphalt(): THREE.Texture {
  const size = 1024, random = randomFrom(71);
  const wide = blotches(random, 5), narrow = blotches(random, 23);
  return texture(size, ASPHALT_TILE_M,
    (x, y) => 212 + wide(x / size, y / size) * 26 + narrow(x / size, y / size) * 16 + (random() - 0.5) * 44,
    ctx => {
      // Sealed cracks, kept off the border so the picture still repeats.
      ctx.strokeStyle = 'rgba(90, 90, 92, 0.3)';
      ctx.lineWidth = 2;
      for (let crack = 0; crack < 3; crack++) {
        let x = size * (0.2 + 0.6 * random()), y = size * (0.2 + 0.6 * random()), heading = random() * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(x, y);
        for (let step = 0; step < 12; step++) {
          heading += (random() - 0.5) * 0.9;
          x += Math.cos(heading) * 13;
          y += Math.sin(heading) * 13;
          ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    });
}

function paving(): THREE.Texture {
  const size = 512, rows = 16, columns = 8, random = randomFrom(29);
  const slabs = Array.from({ length: rows * columns }, () => (random() - 0.5) * 20);
  const wide = blotches(random, 4);
  const rowPx = size / rows, columnPx = size / columns;
  return texture(size, PAVING_TILE_M, (x, y) => {
    const row = Math.floor(y / rowPx), shifted = (x + row % 2 * columnPx / 2) % size;
    const joint = y % rowPx < 1 || shifted % columnPx < 1;
    return (joint ? 168 : 216 + slabs[row * columns + Math.floor(shifted / columnPx)]) + wide(x / size, y / size) * 18 + (random() - 0.5) * 12;
  });
}
