import {useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './public-live.css';
type Event={event_id:string;place:string;latitude:number;longitude:number;magnitude:number;depth_km:number;observed_at:string};
type Feed={fetched_at:string;source_url:string;rows:Event[]};
// Use real geospatial coordinates and an interactive basemap, never reference screenshots.
export default function LiveMap({regional=false,onRow}:{regional?:boolean;onRow:(r:string[])=>void}){
 const host=useRef<HTMLDivElement>(null),map=useRef<L.Map|null>(null),layer=useRef<L.LayerGroup|null>(null);
 const [feed,setFeed]=useState<Feed|null>(null),[error,setError]=useState(''),[token,setToken]=useState(''),[busy,setBusy]=useState(false),[mag,setMag]=useState(0);
 async function load(){try{const r=await fetch('/api/enterprise/public/usgs_earthquakes/events?regional='+regional+'&min_magnitude='+mag);if(!r.ok)throw Error('No available public snapshot (HTTP '+r.status+')');setFeed(await r.json());setError('')}catch(e){setFeed(null);setError(String(e))}}
 useEffect(()=>{if(!host.current)return;const m=L.map(host.current).setView(regional?[25.3,51.5]:[15,0],regional?4:2);map.current=m;L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap contributors'}).addTo(m);layer.current=L.layerGroup().addTo(m);return()=>{m.remove();map.current=null;layer.current=null}},[regional]);
 useEffect(()=>{void load();const timer=setInterval(()=>void load(),60000);return()=>clearInterval(timer)},[regional,mag]);
 useEffect(()=>{const g=layer.current;if(!g)return;g.clearLayers();for(const e of feed?.rows||[]){const marker=L.circleMarker([e.latitude,e.longitude],{radius:Math.max(3,Math.min(12,3+e.magnitude)),color:e.magnitude>=5?'#ef465b':e.magnitude>=3?'#f4a53c':'#28a9ff',fillOpacity:.65});const popup=document.createElement('div');popup.textContent=e.place+' · M '+e.magnitude+' · '+e.observed_at;marker.bindPopup(popup).on('click',()=>onRow([e.place,'Magnitude '+e.magnitude,'Depth '+e.depth_km+' km',e.observed_at,'USGS observed earthquake; company impact unassessed'])).addTo(g)}},[feed,onRow]);
 async function refresh(){setBusy(true);try{const r=await fetch('/api/enterprise/public/usgs_earthquakes/refresh',{method:'POST',headers:{Authorization:'Bearer '+token}});if(!r.ok)throw Error('Refresh failed: HTTP '+r.status);await load()}catch(e){setError(String(e))}finally{setBusy(false)}}
 const daily=Object.entries((feed?.rows||[]).reduce<Record<string,number>>((a,e)=>{const d=e.observed_at.slice(0,10);a[d]=(a[d]||0)+1;return a},{})).sort();
 return <div className="public-live"><div ref={host} className="public-map" aria-label="Interactive observed earthquake map"/><p>USGS earthquake observations · {regional?'Middle East region':'Global'} · past seven days. Magnitude is not business exposure.</p><label>Minimum magnitude <input type="number" min="0" max="10" step=".5" value={mag} onChange={e=>setMag(+e.target.value)}/></label><label>Local operator token <input type="password" value={token} onChange={e=>setToken(e.target.value)}/></label><button disabled={busy||token.length<32} onClick={refresh}>Fetch latest USGS events</button><button onClick={load}>Reload stored events</button>{error&&<p role="alert">{error}</p>}{feed&&<><p>{feed.rows.length} events · snapshot fetched {feed.fetched_at}</p><div className="public-bars">{daily.map(([d,n])=><div key={d}><span>{d}</span><i style={{width:(n/Math.max(1,...daily.map(x=>x[1]))*100)+'%'}}/><b>{n}</b></div>)}</div></>}</div>
}
