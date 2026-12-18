export type BuildingPoi = { lon: number; lat: number; kind: 'office' | 'shop' };

const CELL = 0.002;
const cellKey = (x: number, y: number) => `${x}/${y}`;

function contains(ring: number[][], lon: number, lat: number): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [x, y] = ring[i], [xx, yy] = ring[j];
    if ((y > lat) !== (yy > lat) && lon < (xx - x) * (lat - y) / (yy - y) + x) inside = !inside;
  }
  return inside;
}

export class BuildingPoiIndex {
  private readonly cells = new Map<string, BuildingPoi[]>();

  add(lon: number, lat: number, category: string, subclass: string): void {
    const shopTypes = ['shop', 'grocery', 'clothing_store', 'alcohol_shop', 'cafe', 'restaurant', 'fast_food', 'bakery'];
    const kind = category === 'office' ? 'office' : shopTypes.includes(category) || shopTypes.includes(subclass) ? 'shop' : undefined;
    if (!kind || !Number.isFinite(lon) || !Number.isFinite(lat)) return;
    const key = cellKey(Math.floor(lon / CELL), Math.floor(lat / CELL));
    const points = this.cells.get(key) ?? [];
    points.push({ lon, lat, kind });
    this.cells.set(key, points);
  }

  within(polygon: number[][][]): BuildingPoi[] {
    const outer = polygon[0];
    if (!outer || outer.length < 3) return [];
    const xs = outer.map(p => p[0]), ys = outer.map(p => p[1]);
    const result: BuildingPoi[] = [];
    for (let x = Math.floor(Math.min(...xs) / CELL); x <= Math.floor(Math.max(...xs) / CELL); x++) {
      for (let y = Math.floor(Math.min(...ys) / CELL); y <= Math.floor(Math.max(...ys) / CELL); y++) {
        for (const point of this.cells.get(cellKey(x, y)) ?? []) {
          if (contains(outer, point.lon, point.lat) && !polygon.slice(1).some(hole => contains(hole, point.lon, point.lat))) result.push(point);
        }
      }
    }
    return result;
  }
}
