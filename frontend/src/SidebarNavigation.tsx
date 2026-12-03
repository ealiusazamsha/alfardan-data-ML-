import {useEffect,useState} from 'react';
import contract from './referenceContract.json';
import {screenRoute} from './WorkflowPanel';
import {Glyph} from './ExecutiveDashboard';
import './sidebar-navigation.css';
export const moduleNames=['Executive Intelligence','Automotive Intelligence','Hospitality Intelligence','Forecasting & Risk','Data Engineering','ML & AI Observability','Administration & Governance','Knowledge Acquisition','AI Reporting & Automation'];
const icons=['target','car','bed','globe','coins','trend','help','search','bars'];
const modules=moduleNames.map((name,i)=>({name,key:'M'+String(i+1).padStart(2,'0'),icon:icons[i]}));
const storageKey='alfardan-expanded-modules-v1';
function initial(active:string){try{const stored=JSON.parse(sessionStorage.getItem(storageKey)||'[]');return [...new Set([...(Array.isArray(stored)?stored.filter(x=>modules.some(m=>m.key===x)):[]),active].filter(Boolean))] as string[]}catch{return active?[active]:[]}}
export default function SidebarNavigation({id,onNavigate}:{id:string;onNavigate?:()=>void}){
 const active=contract.routes.find(r=>r.id===id)?.module||'';
 const [expanded,setExpanded]=useState<string[]>(()=>initial(active)),[query,setQuery]=useState('');
 useEffect(()=>{if(active)setExpanded(old=>old.includes(active)?old:[...old,active]);setQuery('')},[id,active]);
 useEffect(()=>{try{sessionStorage.setItem(storageKey,JSON.stringify(expanded))}catch{}},[expanded]);
 const q=query.trim().toLowerCase();
 const groups=modules.map(m=>({...m,children:contract.routes.filter(r=>r.module===m.key&&(m.name.toLowerCase().includes(q)||(r.id+' '+r.title).toLowerCase().includes(q)))})).filter(m=>m.children.length);
 return <nav className="shared-sidebar" aria-label="Workspace navigation">
 <div className="sn-search"><Glyph name="search"/><input aria-label="Search navigation" placeholder="Find a screen…" value={query} onChange={e=>setQuery(e.target.value)}/>{query&&<button aria-label="Clear navigation search" onClick={()=>setQuery('')}>×</button>}</div>
 <div className="sn-caption"><span>WORKSPACE</span><button onClick={()=>setExpanded(expanded.length===modules.length?[]:modules.map(m=>m.key))}>{expanded.length===modules.length?'Collapse all':'Expand all'}</button></div>
 {groups.map(m=>{const open=!!q||expanded.includes(m.key);return <section className="sn-module" key={m.key}><button type="button" className={'sn-parent '+(active===m.key?'sn-active':'')} aria-expanded={open} aria-controls={'nav-'+m.key} onClick={()=>{if(q)setQuery('');setExpanded(old=>old.includes(m.key)?old.filter(k=>k!==m.key):[...old,m.key])}}><Glyph name={m.icon}/><span>{m.name}</span><svg className="sn-chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m5 3 5 5-5 5" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"/></svg></button><div id={'nav-'+m.key} className="sn-children" hidden={!open}>{m.children.map(r=><a key={r.id} href={screenRoute(r.id)} aria-current={r.id===id?'page':undefined} onClick={onNavigate}><span className="sn-id">{r.id}</span><span>{r.title}</span></a>)}</div></section>})}
 {!groups.length&&<p role="status">No matching screens.</p>}
 <div className="sn-footer"><span className="sn-dot"/> Synthetic demo <small>40 screens · 9 modules</small><a href="/data-preview.html">API-backed preview ↗</a></div>
 </nav>
}
