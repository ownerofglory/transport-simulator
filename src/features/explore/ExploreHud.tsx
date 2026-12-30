import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import type { BootstrapResult } from '../../app/useAppBootstrap';
import { useAppState } from '../../app/useAppState';
import type { DemoRoute } from '../../route';
import type { TransportMode } from '../../domain/transport';
import type { CameraMode } from '../../world/CameraController';
import type { SimulatorUiSnapshot } from '../simulation/SimulatorSnapshotStore';
import { CityScreen, placeName } from './CityScreen';
import { ConditionsPanel, formatClock, localHour } from './ConditionsPanel';
import { ContactPanel } from './ContactPanel';
import { DestinationSign } from './DestinationSign';
import { DriveBar } from './DriveBar';
import { Icon } from './icons';
import { RidePicker } from './RidePicker';
import { formatDistance, groupLines, lineColors, mainRoute, oppositeRoute, boardingIndex, stepLine } from './rideNavigation';
import { ViewPicker } from './ViewPicker';
import './explore.css';

export type ExplorePanel = 'line' | 'time' | 'more' | 'contact' | 'city' | null;

// Flipping through lines updates the sign at once, but a world is only built
// for the line the user stops at.
const LINE_SETTLE_MS = 350;

/** Everything drawn over the running ride: what it is, where you sit, and where you are. */
export function ExploreHud({
  catalog, route, snapshot, panel, resumed, credits, conditions, menu, onPanel, onTitleTap, onRestart
}: {
  catalog: BootstrapResult;
  route: DemoRoute;
  snapshot: SimulatorUiSnapshot;
  panel: ExplorePanel;
  /** True when this visit picked up the previous visit's ride. */
  resumed: boolean;
  credits: { summary: string; full: string };
  /** Weather and debug tools for the conditions panel. */
  conditions: ReactNode;
  /** Extra entries for the More menu. */
  menu: ReactNode;
  onPanel: (panel: ExplorePanel) => void;
  onTitleTap: () => void;
  onRestart: () => void;
}) {
  const { state, dispatch } = useAppState();
  const [hidden, setHidden] = useState(false);
  const [previewLine, setPreviewLine] = useState<DemoRoute | null>(null);
  const previewTimer = useRef(0);
  const city = catalog.currentCity!;
  const journey = !!state.realtimeRoute;
  const driving = state.selectedMode === 'driver';
  const lastIndex = route.stations.length - 1;
  const here = Math.min(snapshot.stationIndex, lastIndex);

  const lines = useMemo(() => groupLines(catalog.routes), [catalog.routes]);
  const modes = useMemo(
    () => city.transportModes.filter((mode) => catalog.availableModes.includes(mode.id)),
    [city, catalog.availableModes]
  );
  const opposite = useMemo(() => (journey ? undefined : oppositeRoute(catalog.routes, route)), [journey, catalog.routes, route]);

  const hereRef = useRef(here);
  hereRef.current = here;
  const pickRoute = useCallback((next: DemoRoute, stationIndex?: number) => {
    window.clearTimeout(previewTimer.current);
    setPreviewLine(null);
    // Turning round keeps the stop; another line starts at its beginning.
    const boarding = next.line === route.line ? boardingIndex(next, route.stations[hereRef.current]?.name) : 0;
    dispatch({ type: 'route-selected', routeId: next.id, stationIndex: stationIndex ?? boarding });
  }, [dispatch, route]);
  const pickMode = useCallback((mode: TransportMode) => dispatch({ type: 'transport-mode-selected', mode }), [dispatch]);
  const pickView = useCallback((cameraMode: CameraMode) => dispatch({ type: 'camera-selected', cameraMode }), [dispatch]);
  const restartRef = useRef(onRestart);
  restartRef.current = onRestart;
  const pickStop = useCallback((index: number) => {
    // Going back to the stop this ride began at changes no state, so ask outright.
    if (index === state.selectedStartStation) restartRef.current();
    else dispatch({ type: 'start-station-selected', stationIndex: index });
  }, [dispatch, state.selectedStartStation]);

  const step = useCallback((direction: 1 | -1) => {
    const entry = stepLine(lines, (previewLine ?? route).line, direction);
    if (!entry) return;
    const next = mainRoute(entry);
    setPreviewLine(next);
    window.clearTimeout(previewTimer.current);
    previewTimer.current = window.setTimeout(() => pickRoute(next, 0), LINE_SETTLE_MS);
  }, [lines, previewLine, route, pickRoute]);
  useEffect(() => () => window.clearTimeout(previewTimer.current), []);
  // A city or vehicle change overtakes a line that was still settling.
  useEffect(() => {
    window.clearTimeout(previewTimer.current);
    setPreviewLine(null);
  }, [catalog.routes]);

  const toggleLine = useCallback(() => onPanel(panel === 'line' ? null : 'line'), [onPanel, panel]);

  useEffect(() => {
    if (!panel) return;
    const onKeyDown = (event: KeyboardEvent) => { if (event.key === 'Escape') onPanel(null); };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [panel, onPanel]);

  if (panel === 'city') {
    return (
      <CityScreen cities={catalog.cities} currentId={state.selectedCityId} onClose={() => onPanel(null)}
        onSelect={(cityId) => { onPanel(null); dispatch({ type: 'city-selected', cityId }); }} />
    );
  }

  const creditsLine = (
    <details className="xp-credits">
      <summary>{credits.summary}</summary>
      <p>{credits.full}</p>
    </details>
  );
  if (hidden) {
    return (
      <div className="xp xp-hidden">
        <button className="xp-pill" onClick={() => setHidden(false)}>Show controls</button>
        {creditsLine}
      </div>
    );
  }

  const shown = previewLine ?? route;
  const sign = (
    <DestinationSign line={shown.line} destination={shown.destination} open={panel === 'line'} canStep={!journey && lines.length > 1}
      hint={panel === 'line' ? 'Close the list' : modes.length > 1 ? 'Change line or vehicle' : 'Change line or stop'}
      onToggle={toggleLine} onStep={step} />
  );
  const startM = route.stations[here]?.distanceM ?? 0;
  const nextM = route.stations[here + 1]?.distanceM ?? startM;
  const atStop = snapshot.doorsOpen || snapshot.tripComplete || here === lastIndex;
  const progress = atStop || nextM <= startM ? 1 : Math.min(1, Math.max(0, (snapshot.distanceM - startM) / (nextM - startM)));
  const status = snapshot.tripComplete || here === lastIndex ? `Last stop: ${route.stations[lastIndex]?.name}`
    : snapshot.doorsOpen ? `At ${route.stations[here]?.name}` : `Next: ${route.stations[here + 1]?.name}`;
  const clock = formatClock(state.selectedTime === 'auto' ? localHour() : state.selectedTime);

  return (
    <div className="xp" data-driving={driving}>
      <div className="xp-top">
        <div className="xp-top-left">
          <button className="xp-station" onClick={() => onPanel('city')}>
            <Icon name="pin" size={28} />
            <span><strong>{placeName(city)}</strong><span>Change city</span></span>
          </button>
          {resumed && <ResumedNotice route={route} from={state.selectedStartStation} here={here} onFromStart={() => pickStop(0)} />}
        </div>
        <div className="xp-top-right">
          <button className="xp-pill" aria-expanded={panel === 'time'} aria-label={`${clock}, change time and traffic`}
            onClick={() => onPanel(panel === 'time' ? null : 'time')}>
            <Icon name="sun" />{clock}
          </button>
          <button className="xp-pill xp-wide" onClick={() => { onPanel(null); setHidden(true); }}>Hide controls</button>
          <button className="xp-pill xp-more" aria-label="Contact" title="Contact" aria-expanded={panel === 'contact'} onClick={() => onPanel(panel === 'contact' ? null : 'contact')}><Icon name="info" /></button>
          <button className="xp-pill xp-more" aria-label="More" title="More" aria-expanded={panel === 'more'} onClick={() => onPanel(panel === 'more' ? null : 'more')}><Icon name="more" /></button>
        </div>
      </div>

      {panel === 'time' && <ConditionsPanel events={!!city.createEvents} onClose={() => onPanel(null)} onTitleTap={onTitleTap}>{conditions}</ConditionsPanel>}
      {panel === 'contact' && <ContactPanel onClose={() => onPanel(null)} />}
      {panel === 'more' && (
        <div className="xp-panel xp-menu" role="group" aria-label="More">
          {menu}
          <button className="xp-narrow" onClick={() => { onPanel(null); setHidden(true); }}>Hide controls</button>
        </div>
      )}
      {panel === 'line' && (
        <div className="xp-panel xp-ride" role="dialog" aria-label="Change the ride">
          <div className="xp-panel-head xp-wide">
            <h2>Change the ride</h2>
            <button className="xp-round" aria-label="Close" title="Close" onClick={() => onPanel(null)}><Icon name="close" /></button>
          </div>
          <div className="xp-panel-sign xp-narrow">{sign}</div>
          <RidePicker key={city.id} cityId={city.id} modes={modes} selectedMode={state.selectedTransportMode} lines={lines} route={route}
            opposite={opposite} stationIndex={here} onMode={pickMode} onRoute={pickRoute} onStop={journey ? undefined : pickStop} />
        </div>
      )}

      <div className="xp-dock">
        <div className="xp-now">
          {sign}
          <div className="xp-progress" style={{ '--line': lineColors(route.color).background } as React.CSSProperties}>
            <div>
              <div className="xp-progress-text">
                <span>{status}</span>
                <span>{atStop ? 'Doors open' : <>{formatDistance(nextM - snapshot.distanceM)}<span className="xp-wide"> · {snapshot.speedKph} km/h</span></>}</span>
              </div>
              <div className="xp-bar"><div style={{ transform: `scaleX(${progress})` }} /></div>
            </div>
            <button className="xp-round" aria-label={state.paused ? 'Resume' : 'Pause'} title={state.paused ? 'Resume' : 'Pause'}
              onClick={() => dispatch({ type: 'pause-changed', paused: !state.paused })}><Icon name={state.paused ? 'play' : 'pause'} size={20} /></button>
          </div>
        </div>
        <div className="xp-seat">
          {driving ? (
            <DriveBar snapshot={snapshot} onStop={() => {
              dispatch({ type: 'start-station-selected', stationIndex: Math.min(here, lastIndex - 1) });
              dispatch({ type: 'ride-mode-selected', mode: 'ride' });
            }} />
          ) : state.selectedCameraMode === 'cab' && !journey && (
            <button className="xp-drive-start" onClick={() => {
              // Driving begins at the stop just served rather than back at the first one.
              dispatch({ type: 'start-station-selected', stationIndex: Math.min(here, lastIndex - 1) });
              dispatch({ type: 'ride-mode-selected', mode: 'driver' });
              onPanel(null);
            }}>Drive it yourself</button>
          )}
          {creditsLine}
          <div className="xp-view-box">
            <ViewPicker selected={state.selectedCameraMode} onSelect={pickView} />
          </div>
        </div>
      </div>
    </div>
  );
}

/** Greets a returning visitor; leaves with their first tap or at the next stop. */
function ResumedNotice({ route, from, here, onFromStart }: { route: DemoRoute; from: number; here: number; onFromStart: () => void }) {
  const [start] = useState({ routeId: route.id, station: from, name: route.stations[from]?.name });
  const [dismissed, setDismissed] = useState(false);
  useEffect(() => {
    const dismiss = () => setDismissed(true);
    window.addEventListener('click', dismiss);
    return () => window.removeEventListener('click', dismiss);
  }, []);
  useEffect(() => {
    if (route.id !== start.routeId || here > start.station) setDismissed(true);
  }, [route.id, here, start]);
  if (dismissed) return null;
  return (
    <div className="xp-resumed" role="status">
      <span><strong>Back on your last ride</strong><span>You left at {start.name}</span></span>
      {start.station > 0 && <button className="xp-outline" onClick={onFromStart}>From first stop</button>}
    </div>
  );
}
