import type { SurveyModel } from './SurveyModels';

export type SceneryKit = Record<string, Omit<SurveyModel, 'placements'>>;

/** Loads a compressed set of Blender models. */
export async function loadSceneryKit(url: string): Promise<SceneryKit> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Missing scenery kit ${url}`);
  const body = response.headers.get('content-encoding') === 'gzip' ? response.body : response.body?.pipeThrough(new DecompressionStream('gzip'));
  if (!body) throw new Error(`Missing scenery kit body ${url}`);
  return new Response(body).json();
}
