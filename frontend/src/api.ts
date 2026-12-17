export type User = { id:number; username:string; email:string; role:"researcher"|"contributor"|"reviewer"|"admin" };
export type Topic = { name:string; slug:string };
export type Region = { name:string; slug:string };
export type Version = { version:number; status:string; publication_date:string|null; external_url:string; row_count:number; columns:{name:string; data_type:string; unit:string; description:string}[]; feedback:string };
export type Dataset = { slug:string; title:string; description:string; topic:Topic; region:Region; publisher:string; original_source:string; license_terms:string; collection_method:string; coverage_start:string|null; coverage_end:string|null; versions:Version[]; saved:boolean };
export type Trend = { dataset:Dataset; downloads:number; daily:{date:string; count:number}[] };
export type Page = { count:number; page:number; page_size:number; results:Dataset[] };

const apiBase = import.meta.env.VITE_API_BASE_URL || "/api/v1";
function csrf() { return document.cookie.split(";").map(v=>v.trim()).find(v=>v.startsWith("csrftoken="))?.split("=")[1] || ""; }
async function request<T>(path:string, init:RequestInit={}) {
  const method=(init.method||"GET").toUpperCase();
  const headers=new Headers(init.headers); if (method!=="GET") { headers.set("X-CSRFToken", decodeURIComponent(csrf())); headers.set("Content-Type", "application/json"); }
  const response=await fetch(`${apiBase}${path}`, {...init, headers, credentials:"include"});
  if (!response.ok) { let body:any={}; try { body=await response.json(); } catch {} const e:any=new Error(body?.error?.message || `Request failed (${response.status})`); e.status=response.status; throw e; }
  return response.status===204 ? undefined as T : response.json() as Promise<T>;
}
export const api={
  me:()=>request<User>("/auth/me/"),
  login:(data:{username:string;password:string})=>request<User>("/auth/login/",{method:"POST",body:JSON.stringify(data)}),
  register:(data:{username:string;password:string;email:string})=>request<User>("/auth/register/",{method:"POST",body:JSON.stringify(data)}),
  logout:()=>request<void>("/auth/logout/",{method:"POST"}),
  topics:()=>request<Topic[]>("/topics/"), regions:()=>request<Region[]>("/regions/"),
  datasets:(params:URLSearchParams)=>request<Page>(`/datasets/?${params}`), trending:()=>request<{count:number;results:Trend[]}>("/datasets/trending/"),
  dataset:(slug:string)=>request<Dataset>(`/datasets/${slug}/`), version:(slug:string, version:number)=>request<Version>(`/datasets/${slug}/versions/${version}/`),
  preview:(slug:string, version:number)=>request<{version:number;row_count:number;columns:string[];rows:Record<string,string>[]}>(`/datasets/${slug}/versions/${version}/preview/`),
  save:(slug:string, saved:boolean)=>request<{saved:boolean}>(`/datasets/${slug}/save/`,{method:saved?"POST":"DELETE"}),
  download:(slug:string,version:number)=>fetch(`${apiBase}/datasets/${slug}/versions/${version}/download/`,{credentials:"include"}),
  submissions:()=>request<any[]>("/submissions/"),
  submit:(data:FormData)=>fetch(`${apiBase}/submissions/`,{method:"POST",body:data,credentials:"include",headers:{"X-CSRFToken":decodeURIComponent(csrf())}}).then(async r=>{if(!r.ok)throw new Error((await r.json())?.error?.message||"Submission failed");return r.json()}),
  decide:(id:number, data:{decision:string;feedback:string})=>request<any>(`/submissions/${id}/decision/`,{method:"POST",body:JSON.stringify(data)})
};

