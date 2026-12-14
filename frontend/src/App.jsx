import React,{useEffect,useState} from 'react';
import {Routes,Route,Navigate,Link,useNavigate,useParams} from 'react-router-dom';
import {LayoutDashboard,Link2,KeyRound,Activity,LogOut,Plus,Copy,ExternalLink,Trash2,Power,RefreshCw,Download,ShieldCheck} from 'lucide-react';
import api from './api';

function Login(){const [email,setEmail]=useState(''),[password,setPassword]=useState(''),[error,setError]=useState('');const nav=useNavigate();
async function submit(e){e.preventDefault();setError('');try{const r=await api.post('/api/admin/login',{email,password});localStorage.setItem('admin_token',r.data.access_token);nav('/admin');}catch{setError('Invalid email or password');}}
return <main className="login-wrap"><form className="login-card" onSubmit={submit}><div className="brand-icon"><ShieldCheck/></div><h1>Welcome back</h1><p>Sign in to manage your access links.</p>{error&&<div className="error">{error}</div>}<label>Email address</label><input type="email" required value={email} onChange={e=>setEmail(e.target.value)}/><label>Password</label><input type="password" required value={password} onChange={e=>setPassword(e.target.value)}/><button className="primary full">Sign in</button></form></main>}

function Shell({children}){const nav=useNavigate();const items=[['/admin','Dashboard',LayoutDashboard],['/admin/links','Manage Links',Link2],['/admin/credentials','Credentials',KeyRound],['/admin/logs','Access Logs',Activity]];
return <div className="app-shell"><aside className="sidebar"><div className="logo"><span><ShieldCheck/></span><b>LinkVault</b></div><small>WORKSPACE</small>{items.map(([to,label,Icon])=><Link key={to} to={to} className="nav-item"><Icon size={18}/>{label}</Link>)}<div className="sidebar-bottom"><button className="nav-item" onClick={()=>{localStorage.removeItem('admin_token');nav('/login')}}><LogOut size={18}/>Sign out</button></div></aside><section className="main-area"><header className="topbar"><div><span className="dot"/> Secure workspace</div><div className="avatar">A</div></header><div className="content">{children}</div></section></div>}
function Guard({children}){return localStorage.getItem('admin_token')?<Shell>{children}</Shell>:<Navigate to="/login"/>}
function Heading({title,sub,action}){return <div className="page-heading"><div><h1>{title}</h1><p>{sub}</p></div>{action}</div>}
function Dashboard(){const [data,setData]=useState(null);useEffect(()=>{api.get('/api/admin/dashboard').then(r=>setData(r.data)).catch(()=>{});},[]);
const cards=[['Total Links','total_links',Link2],['Active Credentials','active_credentials',KeyRound],['Successful Logins','successful_logins',ShieldCheck],['Failed Logins','failed_logins',Activity]];
return <><Heading title="Dashboard" sub="Overview of your link access workspace."/><div className="stats">{cards.map(([label,key,Icon])=><div className="stat" key={key}><div className="stat-top"><span>{label}</span><Icon size={18}/></div><strong>{data?.[key]??'—'}</strong><small>Live workspace total</small></div>)}</div><div className="panel"><div className="panel-head"><div><h3>Recent activity</h3><p>Latest authentication events</p></div><Link to="/admin/logs" className="text-link">View all</Link></div><ActivityTable rows={data?.recent_activity||[]}/></div></>}
function ActivityTable({rows}){return <div className="table-wrap"><table><thead><tr><th>Event</th><th>Login ID</th><th>Status</th><th>Date</th></tr></thead><tbody>{rows.length?rows.map((x,i)=><tr key={i}><td>{x.event}</td><td>{x.email||'—'}</td><td><span className={'pill '+(x.status==='success'?'green':'red')}>{x.status}</span></td><td>{x.created_at?new Date(x.created_at).toLocaleString():'—'}</td></tr>):<tr><td colSpan="4" className="empty">No activity yet.</td></tr>}</tbody></table></div>}
function Links(){
const [rows,setRows]=useState([]),[show,setShow]=useState(false),[form,setForm]=useState({name:'',url:'',description:'',category:''}),[error,setError]=useState('');
const load=()=>api.get('/api/admin/links').then(r=>setRows(r.data));
useEffect(()=>{load()},[]);
const accessUrl=(x)=>`${window.location.origin}/access/${x.slug}`;
async function copyAccessUrl(x){
    const url=accessUrl(x);
    try {
        await navigator.clipboard.writeText(url);
        alert('Login access link copied!');
    } catch {
        window.prompt('Copy this login access link:', url);
    }
}
function openAccessUrl(x){
    window.open(accessUrl(x), '_blank', 'noopener,noreferrer');
}
async function save(e){
    e.preventDefault();setError('');
    try{
        await api.post('/api/admin/links',form);
        setShow(false);
        setForm({name:'',url:'',description:'',category:''});
        load();
    }catch(err){
        setError(err.response?.data?.detail||'Could not save link');
    }
}
async function toggle(x){await api.put(`/api/admin/links/${x.id}`,{is_active:!x.is_active});load()}
async function del(x){if(confirm(`Delete ${x.name} and its credentials?`)){await api.delete(`/api/admin/links/${x.id}`);load()}}
return <>
<Heading title="Manage Links" sub="Create and manage destinations protected by unique credentials." action={<button className="primary" onClick={()=>setShow(true)}><Plus size={17}/> Add link</button>}/>
<div className="panel">
<div className="panel-head"><h3>Your links <span className="count">{rows.length}</span></h3></div>
<div className="table-wrap">
<table>
<thead><tr><th>Link</th><th>Destination</th><th>Login Access Link</th><th>Credentials</th><th>Status</th><th>Actions</th></tr></thead>
<tbody>
{rows.map(x=><tr key={x.id}>
<td><b>{x.name}</b><small className="subcell">/access/{x.slug}</small></td>
<td className="url">{x.url}</td>
<td>
<div className="access-link-cell">
<code>{accessUrl(x)}</code>
<div className="actions">
<button type="button" title="Copy login access link" onClick={()=>copyAccessUrl(x)}><Copy size={15}/></button>
<button type="button" title="Open login page in new tab" onClick={()=>openAccessUrl(x)}><ExternalLink size={15}/></button>
</div>
</div>
</td>
<td>{x.credential_count}</td>
<td><span className={'pill '+(x.is_active?'green':'gray')}>{x.is_active?'Active':'Inactive'}</span></td>
<td><div className="actions"><button title="Toggle status" onClick={()=>toggle(x)}><Power size={16}/></button><button title="Delete" onClick={()=>del(x)}><Trash2 size={16}/></button></div></td>
</tr>)}
{!rows.length&&<tr><td colSpan="6" className="empty">No links yet. Add your first destination.</td></tr>}
</tbody>
</table>
</div>
</div>
{show&&<div className="modal-back"><form className="modal" onSubmit={save}>
<h2>Add a link</h2>{error&&<div className="error">{error}</div>}
<label>Link name</label><input required value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/>
<label>Website URL</label><input required type="url" placeholder="https://example.com" value={form.url} onChange={e=>setForm({...form,url:e.target.value})}/>
<label>Description</label><textarea value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/>
<label>Category</label><input value={form.category} onChange={e=>setForm({...form,category:e.target.value})}/>
<div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShow(false)}>Cancel</button><button className="primary">Create link</button></div>
</form></div>}
</>
}

function Credentials(){const [rows,setRows]=useState([]),[links,setLinks]=useState([]),[form,setForm]=useState({link_id:'',email:'',password:'',notes:''}),[show,setShow]=useState(false),[created,setCreated]=useState(null),[error,setError]=useState('');
const load=()=>api.get('/api/admin/credentials').then(r=>setRows(r.data));useEffect(()=>{load();api.get('/api/admin/links').then(r=>setLinks(r.data))},[]);
async function save(e) {
    e.preventDefault();
    setError('');

    const linkId = Number(form.link_id);
    if (!Number.isInteger(linkId) || linkId <= 0) {
        setError('Please select a valid link.');
        return;
    }

    const payload = {
        link_id: linkId,
        email: form.email.trim() || null,
        password: form.password.trim() || null,
        notes: form.notes.trim() || null
    };

    try {
        const response = await api.post('/api/admin/credentials', payload);

        setCreated(response.data);
        setShow(false);
        setForm({ link_id: '', email: '', password: '', notes: '' });
        await load();
    } catch (err) {
        console.error('Credential creation failed:', err.response?.data || err);

        const detail = err.response?.data?.detail;
        if (Array.isArray(detail)) {
            setError(detail.map(item => {
                const field = Array.isArray(item.loc) ? item.loc.slice(1).join('.') : 'field';
                return `${field}: ${item.msg}`;
            }).join(' | '));
        } else if (typeof detail === 'string') {
            setError(detail);
        } else {
            setError('Could not create credential. Check the selected link and entered values.');
        }
    }
}
async function reset(x){if(!confirm(`Reset password for ${x.email}?`))return;const r=await api.post(`/api/admin/credentials/${x.id}/reset-password`,{});setCreated({...r.data,email:x.email,link_name:x.link_name})}
async function toggle(x){await api.put(`/api/admin/credentials/${x.id}/status`,{is_active:!x.is_active});load()}
async function del(x){if(confirm(`Delete credential ${x.email}?`)){await api.delete(`/api/admin/credentials/${x.id}`);load()}}
const copy=(v)=>navigator.clipboard.writeText(v);
return <><Heading title="Credentials" sub="Each credential is bound to exactly one link." action={<><a className="secondary button-link" href={`${import.meta.env.VITE_API_URL||'http://localhost:8000'}/api/admin/export/credentials`} onClick={e=>{e.preventDefault();api.get('/api/admin/export/credentials',{responseType:'blob'}).then(r=>{const u=URL.createObjectURL(r.data),a=document.createElement('a');a.href=u;a.download='credentials.csv';a.click();URL.revokeObjectURL(u)})}}><Download size={16}/> Export CSV</a><button className="primary" onClick={()=>setShow(true)}><Plus size={17}/> Create credential</button></>}/><div className="panel"><div className="table-wrap"><table><thead><tr><th>Login ID</th><th>Assigned link</th><th>Last login</th><th>Status</th><th>Actions</th></tr></thead><tbody>{rows.map(x=><tr key={x.id}><td><b>{x.email}</b><button className="inline-copy" onClick={()=>copy(x.email)}><Copy size={13}/></button></td><td>{x.link_name}</td><td>{x.last_login?new Date(x.last_login).toLocaleString():'Never'}</td><td><span className={'pill '+(x.is_active?'green':'gray')}>{x.is_active?'Active':'Disabled'}</span></td><td><div className="actions"><button title="Reset password" onClick={()=>reset(x)}><RefreshCw size={16}/></button><button title="Enable/disable" onClick={()=>toggle(x)}><Power size={16}/></button><button title="Delete" onClick={()=>del(x)}><Trash2 size={16}/></button></div></td></tr>)}{!rows.length&&<tr><td colSpan="5" className="empty">No credentials created yet.</td></tr>}</tbody></table></div></div>{show&&<div className="modal-back"><form className="modal" onSubmit={save}><h2>Create credential</h2>{error&&<div className="error">{error}</div>}<label>Assign to link</label><select required value={form.link_id} onChange={e=>setForm({...form,link_id:e.target.value})}><option value="">Select a link</option>{links.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select><label>Login email (optional)</label><input type="email" placeholder="Auto-generate if blank" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/><label>Password (optional)</label><input type="text" placeholder="Auto-generate if blank; min 12 characters" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/><label>Notes</label><textarea value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})}/><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShow(false)}>Cancel</button><button className="primary">Generate credential</button></div></form></div>}{created&&<div className="modal-back"><div className="modal"><h2>Credential ready</h2><p className="warning">Copy this password now. It is stored as a secure hash and cannot be viewed again.</p><label>Login email</label><div className="copy-field">{created.email}<button onClick={()=>copy(created.email)}><Copy size={15}/></button></div><label>Password</label><div className="copy-field">{created.password}<button onClick={()=>copy(created.password)}><Copy size={15}/></button></div><button className="primary full" onClick={()=>setCreated(null)}>Done</button></div></div>}</>}
function Logs(){const [rows,setRows]=useState([]);useEffect(()=>{api.get('/api/admin/access-logs').then(r=>setRows(r.data))},[]);return <><Heading title="Access Logs" sub="Review successful and failed authentication events."/><div className="panel"><ActivityTable rows={rows.map(x=>({...x,event:x.event_type,email:x.email}))}/></div></>}
function Access(){const {slug}=useParams();const [info,setInfo]=useState(null),[email,setEmail]=useState(''),[password,setPassword]=useState(''),[err,setErr]=useState(''),[session,setSession]=useState(null);
useEffect(()=>{api.get(`/api/access/${slug}`).then(r=>setInfo(r.data)).catch(()=>setErr('This access page is unavailable.'))},[slug]);
async function submit(e){e.preventDefault();setErr('');try{const r=await api.post(`/api/access/${slug}/login`,{email,password});setSession(r.data);localStorage.setItem(`link_session_${slug}`,r.data.access_token)}catch{setErr('Invalid credentials or access unavailable')}}
return <main className="login-wrap"><form className="login-card" onSubmit={submit}><div className="brand-icon"><ShieldCheck/></div><h1>{info?.name||'Secure link access'}</h1><p>{info?.description||'Enter the credentials assigned to this link.'}</p>{err&&<div className="error">{err}</div>}{!session?<><label>Email ID</label><input type="email" required value={email} onChange={e=>setEmail(e.target.value)}/><label>Password</label><input type="password" required value={password} onChange={e=>setPassword(e.target.value)}/><button className="primary full">Continue securely</button></>:<><div className="success">Authentication successful.</div><p>Your access is authorized. Continue to the configured destination.</p><a className="primary button-link full center" href={session.destination} target="_blank" rel="noopener noreferrer"><ExternalLink size={16}/> Open website</a></>}</form></main>}
export default function App(){return <Routes><Route path="/login" element={<Login/>}/><Route path="/access/:slug" element={<Access/>}/><Route path="/admin" element={<Guard><Dashboard/></Guard>}/><Route path="/admin/links" element={<Guard><Links/></Guard>}/><Route path="/admin/credentials" element={<Guard><Credentials/></Guard>}/><Route path="/admin/logs" element={<Guard><Logs/></Guard>}/><Route path="*" element={<Navigate to={localStorage.getItem('admin_token')?'/admin':'/login'}/>}/></Routes>}
