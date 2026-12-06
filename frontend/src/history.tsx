import {useEffect,useState} from 'react';

type Entry={id:string;address:string;saved_at:string;expires_at:string};
type Listing={enabled:boolean;entries:Entry[]};

export function ResearchHistory<T>({busy,savedId,canSave,onSave,onOpen,onDelete}:{
 busy:boolean;
 savedId?:string|null;
 canSave:boolean;
 onSave:()=>void;
 onOpen:(report:T)=>void;
 onDelete:(id:string)=>void;
}){
 const [list,setList]=useState<Listing|null>(null);
 const [pending,setPending]=useState(false);
 const [message,setMessage]=useState('');
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/api/history',{signal:controller.signal})
   .then(response=>{
    if(!response.ok)throw Error();
    return response.json();
   })
   .then(setList)
   .catch(()=>{if(!controller.signal.aborted)setMessage('Research history is unavailable.');});
  return ()=>controller.abort();
 },[savedId]);

 async function open(id:string){
  setPending(true);
  setMessage('');
  try{
   const response=await fetch('/api/history/'+id);
   if(!response.ok)throw Error();
   onOpen(await response.json());
  }catch{setMessage('Saved research is unavailable. It may have expired.');}
  finally{setPending(false);}
 }

 async function remove(entry:Entry){
  if(!window.confirm('Delete saved research for '+entry.address+'?'))return;
  setPending(true);
  setMessage('');
  try{
   const response=await fetch('/api/history/'+entry.id,{method:'DELETE'});
   if(!response.ok&&response.status!==404)throw Error();
   setList(current=>current&&{...current,entries:current.entries.filter(item=>item.id!==entry.id)});
   onDelete(entry.id);
   setMessage('Saved research removed.');
  }catch{setMessage('Saved research could not be deleted.');}
  finally{setPending(false);}
 }

 if(!list?.enabled)return message?<p role="status">{message}</p>:null;
 return <section>
  <h2>Local research history</h2>
  <p>Save confirmed public property research for 30 days.</p>
  {canSave&&<button type="button" disabled={busy||pending} onClick={onSave}>Refresh and save research</button>}
  {savedId&&<p role="status">Saved research</p>}
  {message&&<p role="status">{message}</p>}
  {list.entries.length===0?<p>No saved research.</p>:<ul>{list.entries.map(entry=><li key={entry.id}>
   <button type="button" disabled={busy||pending} onClick={()=>open(entry.id)}>{entry.address}</button>
   <span>Expires {new Date(entry.expires_at).toLocaleDateString()}</span>
   <button type="button" disabled={busy||pending} aria-label={'Delete '+entry.address} onClick={()=>remove(entry)}>Delete</button>
  </li>)}</ul>}
 </section>;
}
