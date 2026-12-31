import React,{useState} from 'react'
import {Eye,EyeOff,ArrowRight,Check,ArrowLeft,Mail,LockKeyhole,ShieldCheck,LoaderCircle} from 'lucide-react'
import Trail from './Trail'
import './access.css'

export default function Access({auth,Brand,recover,notice,onDone}){
const [step,go]=useState(recover?'update':'login'),[msg,set]=useState(notice||''),[busy,wait]=useState(false),[visible,show]=useState(false),[email,change]=useState('')
const signup=step==='signup',reset=step==='reset',update=step==='update'
const title={login:'Welcome back',signup:'Create your account',reset:'Reset your password',update:'Choose a new password',sent:'Check your inbox'}
function switchTo(next){go(next);set('');show(false)}
async function submit(e){
 e.preventDefault();if(busy)return
 wait(true);set('')
 const password=new FormData(e.currentTarget).get('password')
 try{
 const url=location.origin+'/'
 const r=reset?await auth.auth.resetPasswordForEmail(email,{redirectTo:url}):update?await auth.auth.updateUser({password}):signup?await auth.auth.signUp({email,password,options:{emailRedirectTo:url}}):await auth.auth.signInWithPassword({email,password})
 if(r.error)throw r.error
 if(update){sessionStorage.removeItem('recover');onDone();return}
 if(r.data.session){onDone();return}
 switchTo('sent')
 }catch(err){set(err.message||'Connection failed. Please retry.')}finally{wait(false)}
}
return <div className="gate">
<div className="poster"><Brand/><div className="story"><span className="caption"><i/> CAREER WORKSPACE</span><h1>Find your next<br/><em>direction.</em></h1><p>Explore Alumnx programs, check your resume and discover roles that fit your skills.</p></div><Trail/></div>
<div className="access"><div className="mobilebrand"><Brand/></div><div className="access-inner">
{step==='sent'?<><span className="mailicon"><Mail/></span><h1>Check your inbox</h1><p>If your address is eligible, a link will arrive at <b>{email}</b>. Open it to continue.</p><button className="link" onClick={()=>switchTo('login')}><ArrowLeft/> Return to sign in</button></>:<>
{!reset&&!update&&<div className="tabs">{[['login','Sign in'],['signup','Sign up']].map(([k,v])=><button key={k} aria-pressed={step===k} onClick={()=>switchTo(k)}>{v}</button>)}</div>}
<h1>{title[step]}</h1>
<p>{signup?'Save your conversations and job matches in one place.':reset?'Enter your email to get a reset link.':update?'Choose at least eight characters.':'Sign in to your Alumnx Compass workspace.'}</p>
<form onSubmit={submit} key={step}>
{!update&&<label>Email address<div className="entry"><Mail/><input required autoComplete="email" placeholder="you@example.com" name="email" type="email" value={email} onChange={e=>change(e.target.value)}/></div></label>}
{!reset&&<div><div className="passline"><label htmlFor="pwd">{update?'New password':'Password'}</label>{!signup&&!update&&<button type="button" onClick={()=>switchTo('reset')}>Forgot password?</button>}</div>
<div className="entry"><LockKeyhole/><input required type={visible?'text':'password'} id="pwd" minLength={signup||update?8:1} autoComplete={signup||update?'new-password':'current-password'} name="password" placeholder={signup||update?'At least 8 characters':'Enter your password'}/><button type="button" aria-label={visible?'Hide password':'Show password'} onClick={()=>show(!visible)}>{visible?<EyeOff/>:<Eye/>}</button></div></div>}
{msg&&<div role="alert" className="error">{msg}</div>}
<button disabled={busy} className="primary">{busy?'Please wait…':reset?'Send reset link':update?'Update password':signup?'Create account':'Sign in'}<ArrowRight size={18}/></button>
{reset&&<button type="button" onClick={()=>switchTo('login')}><ArrowLeft size={16}/> Back to sign in</button>}
</form></>}
<div className="secure"><ShieldCheck size={16}/> Account access by Supabase</div>
</div></div></div>
}
