import {display,floodSourceName,municipalRecords,reportedConflicts,type Report} from './report-evidence';

export function ConflictList({conflicts}:{conflicts:ReturnType<typeof reportedConflicts>}){
 return <ul>{conflicts.map(({field,name,card,local,state},i)=>
  <li key={i}>
   {field}: {name}{card!=null?` card ${card}`:null} reports {display(local,field)}, statewide CAMA reports {display(state,field)}.
  </li>
 )}</ul>;
}

export function EvidenceSummary({report,busy,imageFailed,onPrint}:{report:Report;busy:boolean;imageFailed:boolean;onPrint:()=>void}){
 const {sources}=report;
 const confirmed=sources.parcel?.status==='reported';
 const properties=confirmed?sources.parcel.value?.properties:null;
 const archive=!!report.saved_id&&!sources.parcel?.value?.selection_id;
 const conflicts=reportedConflicts(sources.assessor?.value,municipalRecords(sources));
 const flood=sources.flood;
 const floodName=floodSourceName(flood?.source);
 const matches=Array.isArray(flood?.value)?flood.value:[];
 const zones=[...new Set(matches.map(row=>row.FLD_ZONE).filter(Boolean))];
 return <section aria-labelledby="research-summary-heading">
  <div className="summary-heading">
   <h2 id="research-summary-heading">Research summary</h2>
   <button type="button" disabled={busy} onClick={onPrint}>View printable report</button>
  </div>
  {archive&&<p>Saved snapshot · source dates shown below</p>}
  <dl className="summary-fields">
   <dt>Parcel</dt>
   <dd><strong>{confirmed?'Confirmed in the app':'Confirmation pending'}</strong>
    {properties&&<div>{properties.Location_1||properties.Location} · {properties.Parcel_ID||properties.CAMA_Link||'ID unavailable'}</div>}
   </dd>
   <dt>Building and assessment</dt>
   <dd>{sources.assessor?.status==='reported'?'Source-reported fields available':'Unavailable'}</dd>
   <dt>Aerial imagery</dt>
   <dd>{archive?'Excluded from saved research':imageFailed?'Image delivery failed':sources.imagery?.value?'Export available':'Unavailable'}</dd>
   <dt>Flood screening</dt>
   <dd>
    <span>{zones.length>0?`Reported zone${zones.length===1?'':'s'} ${zones.join(', ')}`:'Flood hazard remains undetermined'}</span>
    {floodName&&<div>{floodName}</div>}
    {flood?.warning&&<div>{flood.warning}</div>}
   </dd>
  </dl>
  {conflicts.length>0&&<div className="summary-conflicts">
   <h3>Conflicts requiring review</h3>
   <ConflictList conflicts={conflicts}/>
  </div>}
  {report.warnings.length>0&&<ul className="warning">{report.warnings.map(warning=><li key={warning}>{warning}</li>)}</ul>}
 </section>;
}
