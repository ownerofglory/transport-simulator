import type { CityDefinition } from '../../cities';
import { Icon } from './icons';
import { Thumb } from './Thumb';

/** Catalog names read "Ulm, Germany 🇩🇪"; signs only carry the place. */
export const placeName = (city: CityDefinition) => city.name.split(',')[0];
const country = (city: CityDefinition) => city.name.split(',')[1]?.trim();

/** Full-screen city choice: a new city replaces the whole world, so it gets its own place. */
export function CityScreen({ cities, currentId, onSelect, onClose }: {
  cities: CityDefinition[];
  currentId: string;
  onSelect: (cityId: string) => void;
  onClose: () => void;
}) {
  const current = cities.find((city) => city.id === currentId);
  return (
    <div className="xp-cities" role="dialog" aria-modal="true" aria-label="Change city">
      <header>
        <h1>Where to?</h1>
        <button className="xp-pill" autoFocus onClick={onClose}><Icon name="close" size={20} />{current ? `Stay in ${placeName(current)}` : 'Close'}</button>
      </header>
      <div className="xp-city-grid">
        {cities.map((city) => (
          <button key={city.id} className="xp-city" aria-pressed={city.id === currentId}
            onClick={() => (city.id === currentId ? onClose() : onSelect(city.id))}>
            <Thumb city={city.id} mode={city.defaultTransportMode} view="chase" />
            <span className="xp-city-text">
              <strong>{placeName(city)}</strong>
              <span>{city.id === currentId ? 'You are here'
                : [country(city), city.transportModes.filter((mode) => mode.available).map((mode) => mode.label).join(', ')].filter(Boolean).join(' · ')}</span>
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
