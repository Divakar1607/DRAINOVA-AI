import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { enterpriseApi } from "../services/enterpriseApi";

export default function DigitalTwinPage() {
  const mountRef = useRef(null);
  const [locations, setLocations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [mode2D, setMode2D] = useState(false);

  useEffect(() => {
    enterpriseApi.getLocations().then((locs) => {
      setLocations(locs);
      if (locs.length) setSelected(locs[1] || locs[0]);
    });
  }, []);

  useEffect(() => {
    if (mode2D || !mountRef.current || locations.length === 0) return;
    const container = mountRef.current;
    const width = container.clientWidth;
    const height = container.clientHeight;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#0b0f0e");
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    camera.position.set(0, 8, 14);
    camera.lookAt(0, 0, 0);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xffffff, 0.7));
    const dirLight = new THREE.DirectionalLight(0x34d399, 1.2);
    dirLight.position.set(5, 10, 7);
    scene.add(dirLight);

    const grid = new THREE.GridHelper(18, 18, 0x065f46, 0x11221c);
    scene.add(grid);

    const meshes = [];
    locations.forEach((loc, idx) => {
      const col = idx % 4;
      const row = Math.floor(idx / 4);
      const x = (col - 1.5) * 3.5;
      const z = (row - 0.5) * 4.0;
      const h = Math.max(0.5, (loc.water_level_pct / 100) * 3.2);
      const color = loc.risk_level === "Critical" ? 0xef4444 : loc.risk_level === "High" ? 0xf97316 : 0x10b981;

      const geo = new THREE.CylinderGeometry(0.65, 0.65, h, 24);
      const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.3, metalness: 0.4 });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, h / 2, z);
      scene.add(mesh);
      meshes.push(mesh);
    });

    let frameId;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      scene.rotation.y += 0.0025;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(frameId);
      renderer.dispose();
    };
  }, [locations, mode2D]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Digital Twin City</h1>
          <p className="text-xs text-emerald-300/80">Interactive 3D Three.js drainage network representation with 2D fallback.</p>
        </div>
        <button
          onClick={() => setMode2D(!mode2D)}
          className="px-3 py-1.5 rounded-xl bg-emerald-900/60 border border-emerald-500/30 text-xs text-emerald-100"
        >
          {mode2D ? "Switch to 3D Twin" : "Switch to 2D Fallback"}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-2 lg:col-span-2 h-[420px]">
          {!mode2D ? (
            <div ref={mountRef} className="w-full h-full rounded-xl overflow-hidden" />
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 h-full items-center">
              {locations.map((l) => (
                <div
                  key={l.id}
                  onClick={() => setSelected(l)}
                  className="p-3 rounded-xl bg-charcoal-950 border border-emerald-500/25 cursor-pointer hover:border-emerald-400"
                >
                  <div className="text-xs font-bold text-emerald-300">{l.code}</div>
                  <div className="w-full h-2 bg-charcoal-800 rounded-full mt-2 overflow-hidden">
                    <div className="h-full bg-emerald-500" style={{ width: `${l.water_level_pct}%` }} />
                  </div>
                  <div className="text-[11px] text-white mt-1">{l.water_level_pct}% full</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="glass-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">Selected Node Telemetry</h2>
          <select
            value={selected?.id || ""}
            onChange={(e) => setSelected(locations.find((l) => l.id === Number(e.target.value)))}
            className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-xs text-white"
          >
            {locations.map((l) => <option key={l.id} value={l.id}>{l.code} – {l.name}</option>)}
          </select>
          {selected && (
            <div className="space-y-2 text-xs pt-2">
              <div className="flex justify-between"><span className="text-emerald-200/70">Zone</span><span className="text-white">{selected.zone}</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Water Level</span><span className="text-white">{selected.water_level_pct}%</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Flow Rate</span><span className="text-white">{selected.flow_rate_lpm} LPM</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Blockage</span><span className="text-white">{selected.blockage_pct}%</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Risk Level</span><span className="font-bold text-emerald-300">{selected.risk_level}</span></div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
