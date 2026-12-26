import React, { useEffect, useMemo, useRef, useState } from 'react';
import { MapState, MapToken, PoketTRPGClient } from '../net/pokettrpgClient';
import { uploadTrainerSpriteIfNeeded } from '../net/uploadTrainerSprite';

function toRgba(color: string, opacity: number): string {
  const hex = (color || '').trim();
  if (/^#?[0-9a-f]{6}$/i.test(hex)) {
    const clean = hex.replace('#', '');
    const r = parseInt(clean.slice(0, 2), 16);
    const g = parseInt(clean.slice(2, 4), 16);
    const b = parseInt(clean.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${opacity})`;
  }
  return color || `rgba(90,90,90,${opacity})`;
}

/** Quoted, because addresses with spaces or brackets otherwise make the picture vanish. */
const cssUrl = (url: string) => `url(${JSON.stringify(url)})`;

/** The part of the map that stays visible: a token past the edge is cut off and looks deleted. */
function keepOnMap(map: MapState, token: MapToken, x: number, y: number) {
  const size = token.size || 32;
  return {
    x: Math.max(0, Math.min((map.width || 960) - size, x)),
    y: Math.max(0, Math.min((map.height || 640) - size, y)),
  };
}

type DragState = {
  tokenId: string;
  offsetX: number;
  offsetY: number;
  x: number;
  y: number;
};

type MapSettings = Omit<MapState, 'tokens'>;

export function MapRoomPanel({
  roomId,
  client,
  isOwner,
  players,
}: {
  roomId: string;
  client: PoketTRPGClient;
  isOwner: boolean;
  players?: Array<{ id: string; username?: string; name?: string }>;
}) {
  const [mapState, setMapState] = useState<MapState | null>(() => client.getMapState(roomId));
  // What the owner typed but has not saved yet. Kept apart from the live map, so that
  // somebody else moving a token does not throw it away.
  const [settingsEdits, setSettingsEdits] = useState<Partial<MapSettings>>({});
  const [tokenEdits, setTokenEdits] = useState<Record<string, Partial<MapToken>>>({});
  const [snapToGrid, setSnapToGrid] = useState<boolean>(true);
  const [drag, setDrag] = useState<DragState | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const unsub = client.on('mapState', payload => {
      if (payload.roomId === roomId) setMapState(payload.state);
    });
    return () => unsub();
  }, [client, roomId]);

  const draft = useMemo<MapState | null>(() => mapState && {
    ...mapState,
    ...settingsEdits,
    tokens: mapState.tokens.map(t => ({ ...t, ...tokenEdits[t.id] })),
  }, [mapState, settingsEdits, tokenEdits]);

  const editSettings = (patch: Partial<MapSettings>) => setSettingsEdits(prev => ({ ...prev, ...patch }));

  const saveSettings = () => {
    // Only what changed, never the tokens: other people may have moved theirs meanwhile.
    client.updateMapState(roomId, settingsEdits);
    setMapState(prev => prev && { ...prev, ...settingsEdits });
    setSettingsEdits({});
  };

  /** Change the tokens starting from the newest map we know, and send it right away. */
  const changeTokens = (change: (tokens: MapToken[], map: MapState) => MapToken[]) => {
    const latest = client.getMapState(roomId) || mapState;
    if (!latest) return;
    const tokens = change(latest.tokens, latest);
    client.updateMapState(roomId, { tokens });
    setMapState({ ...latest, tokens });
  };

  const canDragToken = (token: MapToken) =>
    isOwner || (!mapState?.lockTokens && (!token.ownerId || token.ownerId === client.user?.id));

  const handlePointerDown = (token: MapToken, e: React.PointerEvent<HTMLDivElement>) => {
    if (!canDragToken(token) || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    setDrag({
      tokenId: token.id,
      offsetX: e.clientX - rect.left - token.x,
      offsetY: e.clientY - rect.top - token.y,
      x: token.x,
      y: token.y,
    });
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const token = drag && mapState?.tokens.find(t => t.id === drag.tokenId);
    if (!drag || !token || !mapState || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    setDrag({ ...drag, ...keepOnMap(mapState, token, e.clientX - rect.left - drag.offsetX, e.clientY - rect.top - drag.offsetY) });
  };

  const handlePointerUp = () => {
    const token = drag && mapState?.tokens.find(t => t.id === drag.tokenId);
    setDrag(null);
    if (!drag || !token || !mapState) return;
    let { x, y } = drag;
    if (snapToGrid && mapState.gridSize) {
      const snap = mapState.gridSize;
      ({ x, y } = keepOnMap(mapState, token, Math.round(x / snap) * snap, Math.round(y / snap) * snap));
    }
    setMapState({ ...mapState, tokens: mapState.tokens.map(t => t.id === token.id ? { ...t, x, y } : t) });
    client.moveMapToken(roomId, token.id, x, y);
  };

  const updateDraftToken = (tokenId: string, patch: Partial<MapToken>) =>
    setTokenEdits(prev => ({ ...prev, [tokenId]: { ...prev[tokenId], ...patch } }));

  const saveTokens = () => {
    changeTokens(tokens => tokens.map(t => ({ ...t, ...tokenEdits[t.id] })));
    setTokenEdits({});
  };

  const removeToken = (tokenId: string) => changeTokens(tokens => tokens.filter(t => t.id !== tokenId));

  const newId = (prefix: string) => `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;

  const addToken = () => changeTokens((tokens, map) => [
    ...tokens,
    { id: newId('token'), name: 'Token', x: 40, y: 40, size: map.gridSize || 32, color: '#5aa2ff' },
  ]);

  const addTrainerToken = async () => {
    let stored = '';
    try { stored = localStorage.getItem('ttrpg.trainerImage') || ''; } catch {}
    const sprite = await uploadTrainerSpriteIfNeeded(client.getServerEndpoint(), stored);
    changeTokens((tokens, map) => [...tokens, {
      id: newId('trainer'),
      name: 'Trainer',
      x: 40,
      y: 40,
      size: map.gridSize || 32,
      color: '#3cb371',
      sprite: sprite || undefined,
      ownerId: client.user?.id || undefined,
    }]);
  };

  const addTeamTokens = () => changeTokens((tokens, map) => {
    const size = map.gridSize || 32;
    const spacing = size + 8;
    return [...tokens, ...Array.from({ length: 6 }, (_, idx) => ({
      id: newId(`team-${idx}`),
      name: `P${idx + 1}`,
      x: 40 + (idx % 3) * spacing,
      y: 40 + Math.floor(idx / 3) * spacing,
      size,
      color: '#5aa2ff',
      ownerId: client.user?.id || undefined,
    }))];
  });

  const addPlayerTokens = () => changeTokens((tokens, map) => {
    const size = map.gridSize || 32;
    const spacing = size + 10;
    // Everybody gets a token when they join, so only add the ones that are missing.
    const missing = (players || []).filter(pl => !tokens.some(t => t.ownerId === pl.id));
    return [...tokens, ...missing.map((pl, idx) => ({
      id: `player-${pl.id}`,
      name: pl.username || pl.name || 'Player',
      x: 40 + (idx % 4) * spacing,
      y: 40 + Math.floor(idx / 4) * spacing,
      size,
      color: '#f1a33c',
      ownerId: pl.id,
    }))];
  });

  const snapAllTokens = () => changeTokens((tokens, map) => {
    const snap = map.gridSize;
    if (!snap) return tokens;
    return tokens.map(t => ({ ...t, ...keepOnMap(map, t, Math.round(t.x / snap) * snap, Math.round(t.y / snap) * snap) }));
  });

  const clearAllTokens = () => {
    if (confirm('Clear all tokens?')) changeTokens(() => []);
  };

  const gridStyle = useMemo(() => {
    if (!mapState) return {} as React.CSSProperties;
    if (!mapState.showGrid) return {} as React.CSSProperties;
    const color = toRgba(mapState.gridColor, mapState.gridOpacity);
    const size = mapState.gridSize;
    return {
      backgroundImage: `linear-gradient(to right, ${color} 1px, transparent 1px), linear-gradient(to bottom, ${color} 1px, transparent 1px)`,
      backgroundSize: `${size}px ${size}px`,
    } as React.CSSProperties;
  }, [mapState]);

  if (!mapState) {
    return <div className="dim">Map state not available yet.</div>;
  }

  const width = mapState.width || 960;
  const height = mapState.height || 640;
  const showLabels = mapState.showLabels ?? true;

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: 12 }}>
      {isOwner && draft && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(110px, 1fr))', gap: 8, alignItems: 'end' }}>
          <label style={{ display: 'grid', gap: 4 }}>
            Background URL
            <input value={draft.background || ''} onChange={e => editSettings({ background: e.target.value })} placeholder="https://..." />
          </label>
          <label style={{ display: 'grid', gap: 4 }}>
            Width
            <input type="number" min={200} value={draft.width} onChange={e => editSettings({ width: Number(e.target.value) || 960 })} />
          </label>
          <label style={{ display: 'grid', gap: 4 }}>
            Height
            <input type="number" min={200} value={draft.height} onChange={e => editSettings({ height: Number(e.target.value) || 640 })} />
          </label>
          <label style={{ display: 'grid', gap: 4 }}>
            Grid Size
            <input type="number" min={8} max={128} value={draft.gridSize} onChange={e => editSettings({ gridSize: Number(e.target.value) || 32 })} />
          </label>
          <label style={{ display: 'grid', gap: 4 }}>
            Grid Opacity
            <input type="number" min={0} max={1} step={0.05} value={draft.gridOpacity} onChange={e => editSettings({ gridOpacity: Number(e.target.value) || 0.35 })} />
          </label>
          <label style={{ display: 'grid', gap: 4 }}>
            Grid Color
            <input value={draft.gridColor} onChange={e => editSettings({ gridColor: e.target.value })} placeholder="#5a5a5a" />
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <input type="checkbox" checked={draft.showGrid} onChange={e => editSettings({ showGrid: e.target.checked })} />
            Show Grid
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <input type="checkbox" checked={draft.showLabels ?? true} onChange={e => editSettings({ showLabels: e.target.checked })} />
            Show Labels
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <input type="checkbox" checked={draft.lockTokens ?? false} onChange={e => editSettings({ lockTokens: e.target.checked })} />
            Lock Tokens
          </label>
          <button
            type="button"
            className="mini secondary"
            onClick={() => editSettings({ background: '' })}
          >
            Clear Background
          </button>
          <button
            type="button"
            className="mini"
            onClick={() => editSettings({ showGrid: !draft.showGrid })}
          >
            Toggle Grid
          </button>
          <button
            type="button"
            onClick={saveSettings}
            style={{ gridColumn: '1 / -1' }}
          >
            Save Map Settings
          </button>
          <div style={{ gridColumn: '1 / -1', display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button type="button" onClick={addToken} className="mini">
              + Add Token
            </button>
            <button type="button" onClick={addTrainerToken} className="mini">
              + Trainer Token
            </button>
            <button type="button" onClick={addTeamTokens} className="mini">
              + Team Tokens
            </button>
            <button type="button" onClick={addPlayerTokens} className="mini">
              + Player Tokens
            </button>
            <button type="button" onClick={snapAllTokens} className="mini secondary">
              Snap All to Grid
            </button>
            <button type="button" onClick={clearAllTokens} className="mini secondary">
              Clear Tokens
            </button>
          </div>
          {draft.tokens.length > 0 && (
            <div style={{ gridColumn: '1 / -1', display: 'grid', gap: 6, overflowX: 'auto' }}>
              {draft.tokens.map(token => (
                <div key={token.id} style={{ display: 'grid', gridTemplateColumns: 'minmax(90px, 1fr) 90px 90px 90px 90px auto', gap: 6, alignItems: 'center' }}>
                  <input value={token.name} onChange={e => updateDraftToken(token.id, { name: e.target.value })} />
                  <input type="number" min={8} value={token.size || 32} onChange={e => updateDraftToken(token.id, { size: Number(e.target.value) || 32 })} />
                  <input value={token.color || ''} onChange={e => updateDraftToken(token.id, { color: e.target.value })} placeholder="#5aa2ff" />
                  <input value={token.ownerId || ''} onChange={e => updateDraftToken(token.id, { ownerId: e.target.value })} placeholder="ownerId" />
                  <input value={token.sprite || ''} onChange={e => updateDraftToken(token.id, { sprite: e.target.value })} placeholder="sprite url" />
                  <button type="button" className="mini secondary" onClick={() => removeToken(token.id)}>Remove</button>
                </div>
              ))}
              <button type="button" onClick={saveTokens} className="mini">
                Save Tokens
              </button>
            </div>
          )}
        </div>
      )}

      <div style={{ overflow: 'auto' }}>
      <div
        ref={containerRef}
        style={{
          position: 'relative',
          width,
          height,
          border: '1px solid #444',
          borderRadius: 6,
          overflow: 'hidden',
          backgroundColor: '#1b1b1b',
          backgroundImage: mapState.background ? cssUrl(mapState.background) : undefined,
          backgroundSize: 'cover',
          backgroundPosition: 'center',
        }}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={() => setDrag(null)}
      >
        {mapState.showGrid && (
          <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', ...gridStyle }} />
        )}
        {mapState.tokens.map(token => {
          const size = token.size || 32;
          const canDrag = canDragToken(token);
          const at = drag?.tokenId === token.id ? drag : token;
          return (
            <div key={token.id} style={{ position: 'absolute', left: at.x, top: at.y }}>
              <div
                onPointerDown={(e) => handlePointerDown(token, e)}
                style={{
                  width: size,
                  height: size,
                  borderRadius: 6,
                  background: token.sprite ? `${cssUrl(token.sprite)} center/cover no-repeat` : (token.color || '#58a'),
                  border: '1px solid rgba(255,255,255,0.4)',
                  display: 'grid',
                  placeItems: 'center',
                  color: '#fff',
                  fontSize: 10,
                  fontWeight: 600,
                  cursor: canDrag ? 'grab' : 'not-allowed',
                  userSelect: 'none',
                  // Without this a phone scrolls the page instead of moving the token.
                  touchAction: canDrag ? 'none' : undefined,
                  opacity: canDrag ? 1 : 0.7,
                }}
                title={token.name}
              >
                {!token.sprite && token.name?.slice(0, 2).toUpperCase()}
              </div>
              {showLabels && token.name && (
                <div style={{ marginTop: 2, fontSize: 10, color: '#eee', textShadow: '0 1px 2px rgba(0,0,0,0.7)' }}>
                  {token.name}
                </div>
              )}
            </div>
          );
        })}
      </div>
      </div>
      <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <input type="checkbox" checked={snapToGrid} onChange={e => setSnapToGrid(e.target.checked)} />
        Snap tokens to grid
      </label>
    </div>
  );
}
