import React,{useState,useEffect,useRef} from 'react';
import {createRoot} from 'react-dom/client';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './style.css';
import {ResearchHistory} from './history';
import {ResearchReport} from './research-report';
import {EvidenceSummary} from './evidence-summary';
import {sourceNames,statuses,type Evidence,type Report} from './report-evidence';
function MapView({geo,parcel}:{geo:any;parcel:any}){
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current)return; const point=geo?.coordinates;const map=L.map(ref.current).setView(point?[point.y,point.x]:[41.6,-72.7],point?17:9);
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap contributors',maxZoom:19}).addTo(map);
 if(point)L.circleMarker([point.y,point.x],{radius:7}).addTo(map).bindTooltip('Approximate geocode');
 const features=Array.isArray(parcel)?parcel:parcel?[parcel]:[];
 if(features.length){const layer=L.geoJSON(features,{style:{color:'#e28b22',weight:3,fillOpacity:.15}}).addTo(map);if(layer.getBounds().isValid())map.fitBounds(layer.getBounds(),{maxZoom:18});}
 return ()=>{map.remove();};},[geo,parcel]);
 return <div ref={ref} className="map"/>;
}
function MunicipalRecords({evidence,title,note}:{evidence:Evidence;title:string;note:string}){
 const cards=evidence.value as Array<Record<string,string|number|null>>|null;
 return <section>
  <h2>{title}</h2>
  {!!cards?.length&&<p>{note}</p>}
  {evidence.warning&&<p className="warning">{evidence.warning}</p>}
  {cards?.length?cards.map((card,i)=><dl key={i}>
   {Object.entries(card).map(([label,value])=><React.Fragment key={label}>
    <dt>{label}</dt><dd>{value??'Unavailable'}</dd>
   </React.Fragment>)}
  </dl>):<p>Municipal records unavailable.</p>}
 </section>;
}
function App(){
 const [printable,setPrintable]=useState(false);
 const [address,setAddress]=useState(''),[report,setReport]=useState<Report|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[match,setMatch]=useState<string|undefined>(),[imageFailed,setImageFailed]=useState(false);
 async function run(m?:string,p?:string,save=false){setBusy(true);setError('');setImageFailed(false);try{const r=await fetch('/api/research',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({address,match:m,parcel:p,save})});if(!r.ok)throw Error('Research request failed');setReport(await r.json());}catch(e){setError(String(e));}finally{setBusy(false);}}
 const s=report?.sources;const g=s?.geocode?.status==='reported'?s.geocode.value:null;
 function openSaved(saved:Report){
  setAddress(saved.address);
  setMatch(undefined);
  setReport(saved);
  setError('');
 }
 const matches=s?.geocode?.status==='ambiguous'?s.geocode.value:[];
 if(printable&&report)return <ResearchReport report={report} onBack={()=>setPrintable(false)}/>;
 return <><header>JK <span>PROPERTY INTELLIGENCE</span><small>CONNECTICUT / DEVELOPMENT</small></header><main><h1>Commercial property research</h1><p>Public records workbench · Verify findings before underwriting.</p><form onSubmit={e=>{e.preventDefault();setMatch(undefined);run();}}><input aria-label="Property address" placeholder="Street, city, CT ZIP" value={address} onChange={e=>{setAddress(e.target.value);setReport(null);}} required disabled={busy}/><button disabled={busy}>{busy?'Researching…':'Research property'}</button></form>{busy&&<p role="status">Querying public sources. Individual services may take longer.</p>}{error&&<p role="alert">{error}</p>}
 {report&&<EvidenceSummary report={report} busy={busy} imageFailed={imageFailed} onPrint={()=>setPrintable(true)}/>}
 <ResearchHistory<Report> busy={busy} savedId={report?.saved_id}
  canSave={!!s?.parcel?.value?.selection_id&&!report?.saved_id}
  onSave={()=>run(match,s?.parcel?.value?.selection_id,true)}
  onOpen={openSaved}
  onDelete={id=>setReport(current=>current?.saved_id===id?null:current)}/>
 {report&&s&&<>{matches.length>0&&<section><h2>Choose address</h2>{matches.map((v:any)=><button disabled={busy} key={v.selection_id} onClick={()=>{setMatch(v.selection_id);run(v.selection_id);}}>{v.matchedAddress} · {v.coordinates.y}, {v.coordinates.x}</button>)}</section>}{Array.isArray(s.parcel?.value)&&<section><h2>Confirm parcel</h2>{s.parcel.value.map((v:any,i:number)=><button key={v.selection_id||i} disabled={busy||!v.selection_id} onClick={()=>run(match,v.selection_id)}>{v.properties.Location_1||v.properties.Location} · {v.properties.Parcel_ID||v.properties.CAMA_Link||'ID unavailable'}{!v.selection_id&&' · cannot confirm uniquely'}</button>)}</section>}{(g||s.parcel?.value?.geometry||s.parcel?.value?.length>0)&&<section>{g&&<><h2>{g.matchedAddress}</h2><p>{g.coordinates.y}, {g.coordinates.x} · approximate</p></>}{(!report.saved_id||s.parcel?.value?.selection_id)&&<MapView geo={g} parcel={s.parcel?.value}/>}</section>}<section><h2>Source status</h2><div className="statuses">{Object.entries(s).map(([k,v])=><div key={k}><b>{sourceNames[k]||k}</b> · {statuses[v.status]||v.status}<small>{k!=='flood'&&v.warning}</small><small>{v.retrieved_at}</small><a href={v.source} target="_blank" rel="noreferrer">Source</a></div>)}</div></section><div className="columns"><section><h2>Assessor records</h2>{s.assessor?.value? <dl>{Object.entries(s.assessor.value).map(([k,v]:[string,any])=><React.Fragment key={k}><dt>{k.replaceAll('_',' ')}</dt><dd>{v.status==='missing'?'Unavailable':String(v.value)}</dd></React.Fragment>)}</dl>:<p>Awaiting confirmed parcel.</p>}</section><section><h2>Aerial imagery</h2>{s.imagery?.value?<>{imageFailed?<p>Image failed to load.</p>:<img src={s.imagery.value.display_url} alt="Spring 2023 aerial view" onError={()=>setImageFailed(true)}/>}<p>CT ECO · Spring 2023 · {s.imagery.value.scope}</p></>:<p>Unavailable</p>}<h2>Flood findings</h2>{s.flood?.value?.length?<pre>{JSON.stringify(s.flood.value,null,2)}</pre>:<p>Consult the FEMA map for coverage and effective mapping.</p>}</section></div>{s.hartford_assessor&&<MunicipalRecords evidence={s.hartford_assessor} title="Hartford assessor building cards" note="City-reported card values. Verify the scope of area and story figures with the assessor."/>}{s.waterbury_assessor&&<MunicipalRecords evidence={s.waterbury_assessor} title="Waterbury assessor parcel record" note="City-reported parcel values. Verify the assessment date and building scope with the assessor."/>}<section><h2>External research</h2>{Object.entries(report.links).map(([k,v])=><a className="link" key={k} href={v} target="_blank" rel="noreferrer">{k}</a>)}</section></>}</main></>;
}
createRoot(document.getElementById('root')!).render(<App/>);
