import { Icon } from './icons';

const EMAIL = 'contact@ownerofglory.com';
const GITHUB = 'ownerofglory/transport-simulator';

/** Who runs this project and how to reach them. */
export function ContactPanel({ onClose }: { onClose: () => void }) {
  return (
    <div className="xp-panel xp-contact" role="dialog" aria-label="Contact">
      <div className="xp-panel-head">
        <h2>Contact</h2>
        <button className="xp-round" aria-label="Close" title="Close" onClick={onClose}><Icon name="close" /></button>
      </div>
      <p>Questions, ideas or found a bug? Get in touch.</p>
      <dl>
        <div><dt>Email</dt><dd><a href={`mailto:${EMAIL}`}>{EMAIL}</a></dd></div>
        <div><dt>GitHub</dt><dd><a href={`https://github.com/${GITHUB}`} target="_blank" rel="noreferrer">{GITHUB}</a></dd></div>
      </dl>
      <p>This is an independent project, not a service of any transport operator.</p>
    </div>
  );
}
