import { useEffect, useState } from 'react';
import type { SurveyData } from '../world/scenery/CorridorSurvey';

export function useCorridorSurvey(url?: string) {
  const [result, setResult] = useState<{ url: string; data?: SurveyData }>();
  useEffect(() => {
    if (!url) {
      setResult(undefined);
      return;
    }
    const request = new AbortController();
    async function load(url: string) {
      const response = await fetch(url, { signal: request.signal });
      if (!response.ok || !response.body) throw new Error('Missing corridor data');
      const stream = response.headers.get('content-encoding') === 'gzip'
        ? response.body : response.body.pipeThrough(new DecompressionStream('gzip'));
      const data: SurveyData = await new Response(stream).json();
      if (!data.rail?.length || !data.buildings?.length || !data.terrain?.length || !data.roads?.length || !data.footways?.length) {
        throw new Error('Incomplete corridor data');
      }
      if (!request.signal.aborted) setResult({ url, data });
    }
    void load(url).catch(error => {
      if (request.signal.aborted) return;
      console.warn('Using generic corridor scenery', error);
      setResult({ url });
    });
    return () => request.abort();
  }, [url]);
  return url && result?.url !== url ? null : url ? result?.data : undefined;
}
