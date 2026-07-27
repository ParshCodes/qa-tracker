export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
export async function request<T>(path:string, options?:RequestInit):Promise<T>{
  const response=await fetch(`${API}${path}`,{...options,headers:{"Content-Type":"application/json",...options?.headers},cache:"no-store"});
  if(!response.ok){const body=await response.json().catch(()=>({detail:response.statusText}));throw new Error(body.detail||"Request failed")}
  return response.status===204 ? (undefined as T) : response.json();
}
export type TestCase={id:number;title:string;steps:string;expected_result:string;priority:string;tags:string;linked_requirement?:string};
export type Execution={id:number;test_case_id:number;status:string;comment:string;executed_at?:string;test_case:TestCase};
export type TestRun={id:number;name:string;sprint_name:string;sprint_start:string;sprint_end:string;executions:Execution[]};
export type Defect={id:number;title:string;description:string;severity:string;status:string;source:string;test_case_id?:number;created_at:string};

