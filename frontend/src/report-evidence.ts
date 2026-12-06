export type Evidence={source:string;retrieved_at:string;status:string;value:any;warning?:string};
export type Report={address:string;saved_id?:string|null;sources:Record<string,Evidence>;links:Record<string,string>;warnings:string[]};

export const sourceNames:Record<string,string>={
 geocode:'U.S. Census Geocoder',
 parcel:'Connecticut statewide parcel layer',
 assessor:'Connecticut statewide CAMA',
 hartford_assessor:'Hartford assessor',
 waterbury_assessor:'Waterbury assessor',
 flood:'Flood hazard layer',
 imagery:'CT ECO aerial imagery',
};
export const statuses:Record<string,string>={
 reported:'Source reported', missing:'Unavailable', failed:'Source failed', ambiguous:'Needs confirmation',
 unverified:'Unverified', negative:'Source reported no matching record',
};
export function display(value:unknown,label=""){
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

export function municipalRecords(sources:Report['sources']){
 return ['hartford_assessor','waterbury_assessor'].flatMap(key=>{
  const evidence=sources[key];
  return Array.isArray(evidence?.value)?[{name:sourceNames[key],rows:evidence.value as Record<string,unknown>[]}]:[];
 });
}

export function floodSourceName(endpoint?:string){
 return endpoint?.includes('/USA_Flood_Hazard_Areas_view/')
  ? 'Esri FEMA-derived snapshot'
  : endpoint?.startsWith('https://hazards.fema.gov/') ? 'FEMA National Flood Hazard Layer' : null;
}

type MunicipalRecords={name:string;rows:Record<string,unknown>[]};
type StatewideFields=Record<string,{status:string;value:unknown}>;

export function reportedConflicts(statewide:StatewideFields|undefined,municipal:MunicipalRecords[]){
 return municipal.flatMap(({name,rows})=>rows.flatMap(row=>
  ['Actual year built','Reported living area (sq ft)'].flatMap(field=>{
   const local=row[field];
   const state=statewide?.[field];
   return state?.status==='reported'&&typeof state.value==='number'&&typeof local==='number'&&state.value!==local
    ? [{field,name,card:row['Card number'],local,state:state.value}] : [];
  }),
 ));
}
