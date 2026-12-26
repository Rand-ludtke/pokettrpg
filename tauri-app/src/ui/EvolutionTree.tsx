import React from 'react';
import { evolutionMethod, evolutionTargets } from '../data/evolution';

type TreeSpecies = {
  id: string;
  name: string;
  prevo?: string;
  evos?: string[];
  forme?: string;
  baseSpecies?: string;
};

type Props<T extends TreeSpecies> = {
  pokemon: T;
  pokedex: Record<string, T>;
  renderIcon: (mon: T) => React.ReactNode;
  onNavigate: (id: string) => void;
};

const LINE = '2px solid #999';
/** Families above this size (the Digimon ones reach 60) show only the way to the viewed Pokemon and what follows it. */
const MAX_WHOLE_FAMILY = 30;
const idOf = (name: string) => name.replace(/[^a-z0-9]/gi, '').toLowerCase();

/** The whole evolution line. Every Pokemon gets an arrow from the one it evolves from, so split lines branch. */
export function EvolutionTree<T extends TreeSpecies>({ pokemon, pokedex, renderIcon, onNavigate }: Props<T>) {
  let first = pokemon;
  const walked = new Set([first.id]);
  for (;;) {
    const prevo = first.prevo ? pokedex[idOf(first.prevo)] : undefined;
    if (!prevo || walked.has(prevo.id)) break;
    walked.add(prevo.id);
    first = prevo;
  }

  const family = new Set<string>();
  const collect = (mon: T) => {
    if (family.has(mon.id)) return;
    family.add(mon.id);
    evolutionTargets(mon, pokedex).forEach(({ entry }) => collect(entry));
  };
  collect(first);
  const onlyOwnBranch = family.size > MAX_WHOLE_FAMILY;

  // Some lines join again (several Pokemon evolve into the same one). It is shown under each
  // of them, but what comes after it only once.
  const expanded = new Set<string>();

  const renderMon = (mon: T): React.ReactNode => {
    const current = mon.id === pokemon.id;
    let next = expanded.has(mon.id) ? [] : evolutionTargets(mon, pokedex).map(({ entry }) => entry);
    expanded.add(mon.id);
    if (onlyOwnBranch && !current && walked.has(mon.id)) next = next.filter((child) => walked.has(child.id));
    return (
      <div style={{ display: 'flex', alignItems: 'center' }}>
        <div
          data-evo={mon.id}
          style={{
            flex: 'none',
            maxWidth: 170,
            padding: '4px 6px',
            background: current ? 'rgba(100,200,255,0.15)' : 'transparent',
            borderRadius: 4,
            cursor: current ? 'default' : 'pointer',
          }}
          onClick={() => { if (!current) onNavigate(mon.id); }}
        >
          {renderIcon(mon)}
          <span style={{ fontSize: 11 }}>
            {mon.forme ? <>{mon.baseSpecies}<small>-{mon.forme}</small></> : mon.name}
          </span>
          {mon.id !== first.id && (
            <div style={{ fontSize: 10, color: '#888', marginLeft: 4 }}>{evolutionMethod(mon, pokedex)}</div>
          )}
        </div>
        {next.length > 0 && (
          <>
            <div style={{ flex: 'none', width: 10, borderTop: LINE }} />
            <div>
              {next.map((child, i) => (
                <div key={child.id} style={{ position: 'relative', paddingLeft: 22 }}>
                  {/* The upright line joins the middle of the first branch to the middle of the last. */}
                  {next.length > 1 && (
                    <div style={{ position: 'absolute', left: 0, top: i === 0 ? '50%' : 0, bottom: i === next.length - 1 ? '50%' : 0, borderLeft: LINE }} />
                  )}
                  <div style={{ position: 'absolute', left: 0, top: '50%', width: 14, marginTop: -1, borderTop: LINE }} />
                  <div style={{ position: 'absolute', left: 13, top: '50%', marginTop: -5, borderLeft: '8px solid #999', borderTop: '5px solid transparent', borderBottom: '5px solid transparent' }} />
                  {renderMon(child)}
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    );
  };

  if (evolutionTargets(first, pokedex).length === 0) return <em style={{ color: '#888' }}>Does not evolve</em>;
  return <div style={{ overflowX: 'auto' }}>{renderMon(first)}</div>;
}
