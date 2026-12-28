// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, act } from '@testing-library/react';
import { useState } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppProvider } from '../../app/AppProvider';
import { useAppState } from '../../app/useAppState';
import type { AppState } from '../../app/AppState';
import type { BootstrapResult } from '../../app/useAppBootstrap';
import { stuttgartCity } from '../../cities';
import { routePackages } from '../../route';
import { SimulatorSnapshotStore } from '../simulation/SimulatorSnapshotStore';
import { ExploreHud, type ExplorePanel } from './ExploreHud';

const catalog: BootstrapResult = {
  ready: true, loadingMessage: null, error: null, cities: [stuttgartCity, { ...stuttgartCity, id: 'ulm', name: 'Ulm, Germany' }],
  currentCity: stuttgartCity, routes: routePackages, availableModes: ['stadtbahn', 'bus'], attribution: '', resumed: false
};
let app: AppState;
const onRestart = vi.fn();

function Harness({ resumed = false }: { resumed?: boolean }) {
  const { state } = useAppState();
  app = state;
  const [panel, setPanel] = useState<ExplorePanel>(null);
  const route = routePackages.find((entry) => entry.id === state.selectedRouteId) ?? routePackages[0];
  return (
    <ExploreHud catalog={catalog} route={route} snapshot={new SimulatorSnapshotStore().getSnapshot()} panel={panel} resumed={resumed}
      credits={{ summary: '© OpenStreetMap', full: 'All sources' }} conditions={null} menu={null}
      onPanel={setPanel} onTitleTap={() => {}} onRestart={onRestart} />
  );
}
const open = (resumed?: boolean) => render(<AppProvider><Harness resumed={resumed} /></AppProvider>);
const button = (name: string | RegExp) => screen.getAllByRole('button', { name })[0];

describe('ExploreHud', () => {
  afterEach(() => { cleanup(); vi.useRealTimers(); onRestart.mockClear(); });

  it('changes line, stop and vehicle from the sign', () => {
    open();
    fireEvent.click(button(/Change line or vehicle/));
    fireEvent.click(button('U11'));
    expect(app.selectedRouteId).toBe('u11-event-sample');
    fireEvent.click(button(/Schlossplatz/));
    expect(app.selectedStartStation).toBe(1);
    fireEvent.click(button(/Schlossplatz/));
    expect(onRestart).toHaveBeenCalledOnce();
    const lastStop = screen.getByRole('list').querySelector<HTMLButtonElement>('li:last-child button');
    expect(lastStop?.disabled).toBe(true);
    fireEvent.click(button('Bus'));
    expect(app.selectedTransportMode).toBe('bus');
  });

  it('flips the sign at once but loads only the line it settles on', () => {
    vi.useFakeTimers();
    open();
    const before = app.selectedRouteId;
    fireEvent.click(button('Next line'));
    fireEvent.click(button('Next line'));
    expect(app.selectedRouteId).toBe(before);
    act(() => { vi.advanceTimersByTime(400); });
    expect(app.selectedRouteId).not.toBe(before);
  });

  it('offers time and traffic but no season', () => {
    open();
    fireEvent.click(button(/change time and traffic/));
    expect(button('Busy')).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/season|summer|winter/i);
  });

  it('shows the contact details from the info button', () => {
    open();
    expect(screen.queryByRole('dialog', { name: 'Contact' })).toBeNull();
    fireEvent.click(button('Contact'));
    expect(screen.getByRole('dialog', { name: 'Contact' })).toBeTruthy();
    expect(screen.getByRole('link', { name: /@/ }).getAttribute('href')).toMatch(/^mailto:/);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Contact' })).toBeNull();
  });

  it('offers driving only in the cab', () => {
    open();
    expect(screen.queryByText('Drive it yourself')).toBeNull();
    fireEvent.click(button('Cab'));
    fireEvent.click(button('Drive it yourself'));
    expect(app.selectedMode).toBe('driver');
    fireEvent.click(button('Stop driving'));
    expect(app.selectedMode).toBe('ride');
  });

  it('gives the city its own screen', () => {
    open();
    fireEvent.click(button(/Change city/));
    expect(screen.queryByText('Outside')).toBeNull();
    fireEvent.click(button(/Ulm/));
    expect(app.selectedCityId).toBe('ulm');
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('keeps credits visible with the controls hidden', () => {
    open();
    fireEvent.click(button('Hide controls'));
    expect(screen.getByText('© OpenStreetMap')).toBeTruthy();
    fireEvent.click(button('Show controls'));
    expect(button('Outside')).toBeTruthy();
  });

  it('greets a returning visitor until the first tap', () => {
    open(true);
    expect(screen.getByText('Back on your last ride')).toBeTruthy();
    fireEvent.click(button('Seat'));
    expect(screen.queryByText('Back on your last ride')).toBeNull();
  });
});
