export type User = { id:number; first_name:string; last_name:string; username:string; email:string; phone_number:string; phone_country_code:string; role:"researcher"|"contributor"|"reviewer"|"admin" };
export type Notification = { id:number; title:string; message:string; kind:string; link:string; read_at:string|null; created_at:string };
export type HistoryEntry = { id:number; action:"viewed"|"downloaded"; occurred_at:string; version_number:number|null; dataset:{slug:string;title:string} };
export type Topic = { name:string; slug:string };
export type Region = { name:string; slug:string };
export type Version = { version:number; status:string; publication_date:string|null; external_url:string; row_count:number; columns:{name:string; data_type:string; unit:string; description:string}[]; feedback:string };
export type Dataset = { slug:string; title:string; description:string; topic:Topic; region:Region; publisher:string; original_source:string; license_terms:string; collection_method:string; coverage_start:string|null; coverage_end:string|null; versions:Version[]; saved:boolean };
export type Trend = { dataset:Dataset; downloads:number; daily:{date:string; count:number}[] };
export type Page = { count:number; page:number; page_size:number; results:Dataset[] };

const apiBase = import.meta.env.VITE_API_BASE_URL || "/api/v1";
function csrf() { return document.cookie.split(";").map(v=>v.trim()).find(v=>v.startsWith("csrftoken="))?.split("=")[1] || ""; }
let csrfReady:Promise<void>|null=null;
async function ensureCsrf() { if (!csrf()) { csrfReady ??= fetch(`${apiBase}/auth/csrf/`, {credentials:"include"}).then(()=>{}); await csrfReady; } }
async function request<T>(path:string, init:RequestInit={}) {
  const method=(init.method||"GET").toUpperCase();
  if (method!=="GET" && method!=="HEAD") await ensureCsrf();
  const headers=new Headers(init.headers); if (method!=="GET" && method!=="HEAD") { headers.set("X-CSRFToken", decodeURIComponent(csrf())); headers.set("Content-Type", "application/json"); }
  const response=await fetch(`${apiBase}${path}`, {...init, headers, credentials:"include"});
  if (!response.ok) { let body:any={}; try { body=await response.json(); } catch {} const e:any=new Error(body?.error?.message || Object.values(body?.errors||{})?.flat?.()?.[0] || `Request failed (${response.status})`); e.status=response.status; e.body=body; throw e; }
  return response.status===204 ? undefined as T : response.json() as Promise<T>;
}
export const api={
  csrf:()=>ensureCsrf(),
  me:()=>request<User>("/auth/me/"),
  login:(data:{identifier:string;password:string})=>request<User>("/auth/login/",{method:"POST",body:JSON.stringify(data)}),
  register:(data:Record<string,string>)=>request<User>("/auth/register/",{method:"POST",body:JSON.stringify(data)}),
  logout:()=>request<void>("/auth/logout/",{method:"POST"}),
  topics:()=>request<Topic[]>("/topics/"), regions:()=>request<Region[]>("/regions/"),
  datasets:(params:URLSearchParams)=>request<Page>(`/datasets/?${params}`), trending:()=>request<{count:number;results:Trend[]}>("/datasets/trending/"),
  dataset:(slug:string)=>request<Dataset>(`/datasets/${slug}/`), version:(slug:string, version:number)=>request<Version>(`/datasets/${slug}/versions/${version}/`),
  preview:(slug:string, version:number)=>request<{version:number;row_count:number;columns:string[];rows:Record<string,string>[]}>(`/datasets/${slug}/versions/${version}/preview/`),
  save:(slug:string, saved:boolean)=>request<{saved:boolean}>(`/datasets/${slug}/save/`,{method:saved?"POST":"DELETE"}),
  download:(slug:string,version:number)=>fetch(`${apiBase}/datasets/${slug}/versions/${version}/download/`,{credentials:"include"}),
  submissions:()=>request<any[]>("/submissions/"), mySubmissions:()=>request<any[]>("/submissions/?mine=true"),
  submit:async(data:FormData)=>{await ensureCsrf();return fetch(`${apiBase}/submissions/`,{method:"POST",body:data,credentials:"include",headers:{"X-CSRFToken":decodeURIComponent(csrf())}}).then(async r=>{if(!r.ok)throw new Error((await r.json())?.error?.message||"Submission failed");return r.json()})},
  decide:(id:number, data:{decision:string;feedback:string})=>request<any>(`/submissions/${id}/decision/`,{method:"POST",body:JSON.stringify(data)}),
  account:()=>request<User>("/account/"), updateAccount:(data:Record<string,string>)=>request<User>("/account/",{method:"PATCH",body:JSON.stringify(data)}),
  notifications:()=>request<{unread_count:number;results:Notification[]}>("/notifications/"), readNotification:(id:number)=>request<{unread_count:number}>(`/notifications/${id}/read/`,{method:"POST"}),
  history:()=>request<HistoryEntry[]>("/history/"), clearHistory:()=>request<{cleared:boolean}>("/history/",{method:"DELETE"}), savedDatasets:()=>request<Dataset[]>("/saved-datasets/"),
  settings:()=>request<{email_notifications:boolean;product_notifications:boolean}>("/settings/"), updateSettings:(data:Record<string,boolean>)=>request<any>("/settings/",{method:"PATCH",body:JSON.stringify(data)}),
  changePassword:(data:Record<string,string>)=>request<any>("/settings/password/",{method:"POST",body:JSON.stringify(data)})
};

