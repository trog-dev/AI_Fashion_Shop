export type User={id:number,email:string,full_name:string,role:"admin"|"staff"|"customer",is_active:boolean};
export type Variant={id:number,size:string,color:string,stock:number};
export type Product={id:number,name:string,category_id:number,category:string,description:string,price:number,image:string,active:boolean,variants:Variant[]};
export type Category={id:number,name:string};
export type Order={id:number,user_id:number,recipient:string,phone:string,address:string,status:string,total:number,created_at:string,items:{title:string,quantity:number,unit_price:number}[]};
export const money=(n:number)=>n.toLocaleString("vi-VN")+" đ";
export const statusLabel:Record<string,string>={pending:"Chờ xác nhận",confirmed:"Đã xác nhận",shipping:"Đang giao",delivered:"Đã giao",cancelled:"Đã hủy"};
export const json=(method:string,body:unknown):RequestInit=>({method,headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
export async function api<T>(path:string,token:string|null=null,opts:RequestInit={}):Promise<T>{const headers=new Headers(opts.headers);if(token)headers.set("Authorization","Bearer "+token);const res=await fetch("/api"+path,{...opts,headers});const data=await res.json().catch(()=>null);if(!res.ok)throw new Error(typeof data?.detail==="string"?data.detail:Array.isArray(data?.detail)?data.detail.map((e:{msg:string})=>e.msg).join("; "):"Không kết nối được máy chủ ("+res.status+")");return data as T;}
