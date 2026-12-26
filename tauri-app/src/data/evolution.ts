/**
 * How Pokemon evolve, shared by the dex (what it shows) and the PC (what it allows).
 */

type EvoSpecies = {
  name: string;
  prevo?: string;
  evos?: string[];
  evoType?: string;
  evoLevel?: number;
  evoItem?: string;
  evoCondition?: string;
  evoMove?: string;
};
type EvoDex<T extends EvoSpecies> = Record<string, T>;

const toId = (s: string | undefined) => String(s || '').replace(/[^a-z0-9]/gi, '').toLowerCase();

const hasEvoData = (s: EvoSpecies) => !!(s.evoType || s.evoLevel || s.evoItem || s.evoCondition || s.evoMove);

/**
 * The species `mon` evolves into, without repeats.
 *
 * PBS-derived packs (Soulstones) list the bare species ("CONKELDURR") next to the real
 * target ("Conkeldurr-Orion"). When a target with the same suffix as `mon` exists, the
 * bare one is dropped.
 */
export function evolutionTargets<T extends EvoSpecies>(mon: T, dex: EvoDex<T>): Array<{ id: string; entry: T }> {
  const suffixOf = (name: string) => {
    const at = name.lastIndexOf('-');
    return at > 0 ? name.slice(at + 1) : '';
  };
  const seen = new Set<string>();
  const targets: Array<{ id: string; entry: T }> = [];
  for (const name of mon.evos || []) {
    const id = toId(name);
    if (!dex[id] || seen.has(id)) continue;
    seen.add(id);
    targets.push({ id, entry: dex[id] });
  }
  const suffix = suffixOf(String(mon.name || ''));
  if (!suffix) return targets;
  return targets.filter(({ entry }) =>
    suffixOf(entry.name) || !targets.some((other) => other.entry.name === `${entry.name}-${suffix}`));
}

/**
 * The fields that say how `evo` is reached. Normally they are on `evo` itself. Some packs
 * put them on the first stage instead; a first stage can't have been evolved into, so
 * anything it carries describes the step after it.
 */
function evoFields(evo: EvoSpecies, dex: EvoDex<EvoSpecies>): EvoSpecies {
  const from = evo.prevo ? dex[toId(evo.prevo)] : undefined;
  if (!from || from.prevo || !hasEvoData(from)) return evo;
  if (!hasEvoData(evo)) return { ...from, name: evo.name };
  return { ...evo, evoLevel: evo.evoLevel ?? from.evoLevel };
}

/** What it takes to evolve into `evo`, in words. */
export function evolutionMethod(evo: EvoSpecies, dex: EvoDex<EvoSpecies>): string {
  const f = evoFields(evo, dex);
  if (!hasEvoData(f)) return 'Method not listed';
  const condition = f.evoCondition ? ` (${f.evoCondition})` : '';
  const level = f.evoLevel ? `Lv. ${f.evoLevel}` : 'Level up';
  switch (f.evoType) {
    case 'levelFriendship': return `${level} with high friendship${condition}`;
    case 'levelHold': return `${level} while holding ${f.evoItem || 'the required item'}${condition}`;
    case 'levelMove': return `${level} while knowing ${f.evoMove || 'the required move'}${condition}`;
    case 'useItem': return `Use ${f.evoItem || 'the required item'}${condition}`;
    case 'trade': return `Trade${f.evoItem ? ` while holding ${f.evoItem}` : ''}${condition}`;
    case 'other': return `Special: ${f.evoCondition || 'method not listed'}`;
    default: return `${level}${condition}`;
  }
}

export type EvolutionCheck = {
  method: string;
  /** What is missing. Empty when it can evolve. */
  blockedBy: string;
  /** Set when only the player knows whether the condition was met: ask, then trust the answer. */
  askPlayer: string;
  /** Item used up by evolving. */
  consumes?: string;
};

/**
 * Can `mon` evolve into `evo` right now? The app checks what it can see: the level, the
 * bag and the known moves. It takes the player's word for everything else.
 */
export function checkEvolution(
  mon: { level: number; moves: Array<{ name: string }> },
  evo: EvoSpecies,
  dex: EvoDex<EvoSpecies>,
  bagCount: (item: string) => number,
): EvolutionCheck {
  const f = evoFields(evo, dex);
  const check: EvolutionCheck = { method: evolutionMethod(evo, dex), blockedBy: '', askPlayer: '' };

  if (f.evoType === 'useItem' || f.evoType === 'trade') {
    if (f.evoItem) {
      check.consumes = f.evoItem;
      if (bagCount(f.evoItem) < 1) check.blockedBy = `Needs ${f.evoItem} in Character Sheet inventory`;
    } else if (f.evoType === 'useItem') {
      check.askPlayer = check.method;
    }
    return check;
  }
  if (f.evoType === 'levelMove') {
    if (!f.evoMove) check.askPlayer = check.method;
    else if (!mon.moves.some((m) => toId(m.name) === toId(f.evoMove))) check.blockedBy = `Needs move ${f.evoMove}`;
    return check;
  }
  if (f.evoLevel && f.evoType !== 'levelFriendship' && mon.level < f.evoLevel) {
    check.blockedBy = `Needs level ${f.evoLevel}`;
  }
  if (f.evoType === 'other' || !hasEvoData(f)) check.askPlayer = check.method;
  return check;
}
