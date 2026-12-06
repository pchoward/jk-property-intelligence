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
