import type * as THREE from 'three';
import type { EventChoice } from '../../app/types';
import type { DemoRoute } from '../../route';
import type { InteriorSeatAnchor } from '../../vehicles/interiorSeating';

/** What a city's events may read from the world and where they may intervene. */
export type CityEventsContext = {
  route: DemoRoute;
  activeLaneOffsetM: number;
  oppositeLaneOffsetM: number;
  projectGeo(lat: number, lon: number): THREE.Vector3;
  groundHeight(lat: number, lon: number): Promise<number>;
  /** Puts an object on a track like a vehicle; direction 1 faces along the route. */
  placeOnTrack(object: THREE.Group, distanceM: number, direction: 1 | -1, laneOffsetM: number): void;
  /** Height of the platform below a point beside the track, once the station stands there. */
  platformHeightAt(point: THREE.Vector3): number | undefined;
  vehicleCars: readonly THREE.Group[];
  /** Takes a free seat out of use for other passengers. */
  reserveSeat(car: THREE.Group): InteriorSeatAnchor | null;
  /** Keeps oncoming services out of a stretch of the route. */
  closeOppositeTrack(range: { startM: number; endM: number } | null): void;
};

export type CityEventsFrame = {
  distanceM: number;
  position: THREE.Vector3;
  doorsOpen: boolean;
  underground: boolean;
  deltaSeconds: number;
};

/** Seasonal events and surprises of one city. The world owns it and disposes it. */
export interface CityEvents {
  readonly root: THREE.Object3D;
  setChoice(choice: EventChoice): void;
  setDaylightFactor(daylight: number): void;
  update(frame: CityEventsFrame): void;
  dispose(): void;
}
