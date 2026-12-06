import './research-report.css';
import {reportedConflicts} from './report-evidence';

export type Evidence={source:string;retrieved_at:string;status:string;value:any;warning?:string};
export type Report={address:string;saved_id?:string|null;sources:Record<string,Evidence>;links:Record<string,string>;warnings:string[]};

const sourceNames:Record<string,string>={
 geocode:'U.S. Census Geocoder',
 parcel:'Connecticut statewide parcel layer',
 assessor:'Connecticut statewide CAMA',
 hartford_assessor:'Hartford assessor',
 waterbury_assessor:'Waterbury assessor',
 flood:'Flood hazard layer',
 imagery:'CT ECO aerial imagery',
};
const statuses:Record<string,string>={
 reported:'Source reported', missing:'Unavailable', failed:'Source failed', ambiguous:'Needs confirmation',
 unverified:'Unverified', negative:'Source reported no matching record',
};
const statewideFields=[
 ['State_Use_Description','Property use'],['Actual year built','Actual year built'],
 ['Effective year built','Effective year built'],['Reported living area (sq ft)','Reported living area (sq ft)'],
 ['Reported effective area (sq ft)','Reported effective area (sq ft)'],['Construction type','Construction type'],
 ['Stories','Stories'],['Assessed_Total','Assessed total'],['Valuation_Year','Valuation year'],
];

function display(value:unknown,label=""){
 if(value===null||value===undefined||value==='')return 'Unavailable';
 if(typeof value==='number'){
  if(/year/i.test(label))return String(value);
  const format:Intl.NumberFormatOptions=/^(Assessed|Appraised)/.test(label)
   ? {style:'currency',currency:'USD',maximumFractionDigits:2}
   : {maximumFractionDigits:3};
  return new Intl.NumberFormat('en-US',format).format(value);
 }
 return String(value);
}

export function ResearchReport({report,onBack}:{report:Report;onBack:()=>void}){
 const {sources}=report;
 const parcel=sources.parcel?.status==='reported'?sources.parcel.value:null;
 const attrs=parcel?.properties;
 const statewide=sources.assessor?.value;
 const municipal=['hartford_assessor','waterbury_assessor'].flatMap(key=>{
  const evidence=sources[key];
  return Array.isArray(evidence?.value)?[{name:sourceNames[key],rows:evidence.value as Record<string,unknown>[]}]:[];
 });
 const conflicts=reportedConflicts(statewide,municipal);
 const flood=Array.isArray(sources.flood?.value)?sources.flood.value as Record<string,unknown>[]:[];
 const floodEndpoint=sources.flood?.source;
 const floodSource=floodEndpoint?.includes('/USA_Flood_Hazard_Areas_view/')
  ? 'Esri FEMA-derived snapshot'
  : floodEndpoint?.startsWith('https://hazards.fema.gov/') ? 'FEMA National Flood Hazard Layer' : null;

 return <main className="print-report">
  <nav className="report-controls" aria-label="Report actions">
   <button onClick={onBack}>Back to research</button>
   <button onClick={()=>window.print()}>Print or save PDF</button>
  </nav>
  <article aria-label="Property research report">
   <div className="report-brand">JK PROPERTY INTELLIGENCE</div>
   <h1>Commercial property research report</h1>
   <p className="report-address">{report.address}</p>
   <p className="report-note">Public records for underwriting review. Parcel confirmation identifies the selected record. Verify source-reported values before relying on them.</p>
   <section>
    <h2>Property identification</h2>
    <p className="report-status">{parcel?'Parcel confirmed in the app':'Parcel confirmation pending'}</p>
    {attrs&&<dl>
     <dt>Recorded situs</dt><dd>{display(attrs.Location_1||attrs.Location)}</dd>
     <dt>Municipality</dt><dd>{display(attrs.Property_City||attrs.Town_Name)}</dd>
     <dt>Statewide parcel ID</dt><dd>{display(attrs.Parcel_ID)}</dd>
     <dt>Statewide CAMA key</dt><dd>{display(attrs.CAMA_Link)}</dd>
    </dl>}
    {report.warnings.length>0&&<ul>{report.warnings.map(warning=><li key={warning}>{warning}</li>)}</ul>}
   </section>
   <section>
    <h2>Conflicts requiring review</h2>
    {conflicts.length>0?<ul>{conflicts.map(({field,name,card,local,state},i)=><li key={i}>{field}: {name}{card!=null?` card ${card}`:null} reports {display(local,field)}, statewide CAMA reports {display(state,field)}.</li>)}</ul>
     :<p>No conflicts flagged in comparable returned fields. Check source coverage below.</p>}
   </section>
   <section>
    <h2>Building and assessment evidence</h2>
    {statewide?<><h3>Connecticut statewide CAMA</h3><dl>
     {statewideFields.map(([key,label])=><div className="report-field" key={key}>
      <dt>{label}</dt><dd>{display(statewide[key]?.value,label)}</dd>
     </div>)}
    </dl></>:<p>Statewide building and assessment evidence is unavailable.</p>}
    {municipal.map(({name,rows})=><div key={name}>
     <h3>{name}</h3>
     {rows.map((row,i)=><dl key={i}>{Object.entries(row).map(([label,value])=>
      <div className="report-field" key={label}><dt>{label}</dt><dd>{display(value,label)}</dd></div>
     )}</dl>)}
    </div>)}
   </section>
   <section>
    <h2>Flood screening</h2>
    {floodSource&&<p><strong>{floodSource}</strong></p>}
    {sources.flood?.warning&&<p>{sources.flood.warning}</p>}
    {flood.length>0?<table><thead><tr><th>Zone</th><th>Subtype</th><th>SFHA</th><th>Area ID</th></tr></thead>
     <tbody>{flood.map((row,i)=><tr key={i}><td>{display(row.FLD_ZONE)}</td><td>{display(row.ZONE_SUBTY)}</td>
      <td>{row.SFHA_TF==='T'?'Yes':row.SFHA_TF==='F'?'No':'Unavailable'}</td><td>{display(row.FLD_AR_ID)}</td></tr>)}</tbody>
    </table>:<p>Flood hazard remains undetermined.</p>}
   </section>
   <section>
    <h2>Source record</h2>
    {Object.entries(sources).map(([key,evidence])=><div className="report-source" key={key}>
     <strong>{sourceNames[key]||key}</strong> · {statuses[evidence.status]||evidence.status}
     <div>Retrieved <time dateTime={evidence.retrieved_at}>{new Date(evidence.retrieved_at).toLocaleString('en-US',{timeZone:'UTC',timeZoneName:'short'})}</time></div>
     {evidence.warning&&key!=='flood'&&<div>{evidence.warning}</div>}
     <a href={evidence.source}>{evidence.source}</a>
    </div>)}
    {Object.keys(sources).length===0&&<p>No provider evidence is available.</p>}
   </section>
  </article>
 </main>;
}
