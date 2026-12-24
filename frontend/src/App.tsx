import {useEffect,useRef,useState} from "react";
import type {FormEvent} from "react";
import {api,json,money,statusLabel} from "./api";
import type {User,Product,Category,Variant,Order} from "./api";
import Admin from "./Admin";

type Cart={p:Product,v:Variant,quantity:number};
type Page="shop"|"cart"|"orders"|"manage";
type ChatMessage={q:string,a:string,picks:Product[]};
const demoImages:Record<string,string>={
 "Áo thun cotton Essential":"essential-tee",
 "Sơ mi linen relaxed":"linen-shirt",
 "Quần jean straight":"straight-jeans",
 "Chân váy midi":"midi-skirt",
 "Áo khoác denim":"denim-jacket",
 "Quần tây suông":"tailored-trousers"
};
const categoryImages:Record<string,string>={"Áo":"linen-shirt","Quần":"tailored-trousers","Váy":"midi-skirt","Áo khoác":"denim-jacket"};
const promptOptions=["Áo nào dưới 300.000đ?","Tư vấn đồ đi làm","Cách chọn size quần jean"];
const colorSwatches:Record<string,string>={"Trắng":"#f6f4ed","Kem":"#d9cbb2","Be":"#c5ab8f","Đen":"#252626","Xanh":"#4c6c83","Xanh denim":"#42647f","Nâu":"#8b7052","Xám":"#999a92","Rêu":"#66705a","Hồng nhạt":"#d5b8b8"};
function imageFor(p:Product){
 if(p.image)return {src:"/api"+p.image,demo:false};
 const file=demoImages[p.name];
 return file?{src:"/images/"+file+".webp",demo:true}:null;
}
function Photo({p,showDemo=false,priority=false}:{p:Product,showDemo?:boolean,priority?:boolean}){
 const img=imageFor(p);
 const [failed,setFailed]=useState(false);
 useEffect(()=>setFailed(false),[p.id,img?.src]);
 return <div className="photo-wrap">{img&&!failed?<img className="product-photo" src={img.src} alt={p.name+(img.demo?" — ảnh minh họa":"")} loading={priority?"eager":"lazy"} onError={()=>setFailed(true)}/>:<div className="product-photo empty-photo"><b>MỘC.</b><span>Chưa có ảnh sản phẩm</span></div>}{showDemo&&img?.demo&&!failed&&<span className="illustration-label">Ảnh minh họa</span>}</div>
}
const stockOf=(p:Product)=>p.variants.reduce((n,v)=>n+Math.max(0,v.stock),0);
const prices=[{value:"all",label:"Mọi mức giá"},{value:"under300",label:"Dưới 300.000đ"},{value:"300to500",label:"300.000đ – 500.000đ"},{value:"over500",label:"Trên 500.000đ"}];
function inBudget(n:number,filter:string){return filter==="under300"?n<300000:filter==="300to500"?n>=300000&&n<=500000:filter==="over500"?n>500000:true}
export default function App(){
 const [token,setToken]=useState<string|null>(()=>sessionStorage.getItem("fashion-token")), [user,setUser]=useState<User|null>(null);
 const [page,setPage]=useState<Page>("shop"),[products,setProducts]=useState<Product[]>([]),[categories,setCategories]=useState<Category[]>([]),[q,setQ]=useState(""),[cat,setCat]=useState(""),[sort,setSort]=useState("new"),[price,setPrice]=useState("all"),[onlyStock,setOnlyStock]=useState(false),[loading,setLoading]=useState(true),[catalogError,setCatalogError]=useState("");
 const [selected,setSelected]=useState<Product|null>(null),[variant,setVariant]=useState<number>(0),[quantity,setQuantity]=useState(1),[cart,setCart]=useState<Cart[]>([]);
 const [auth,setAuth]=useState<"login"|"register"|null>(null),[notice,setNotice]=useState(""),[orders,setOrders]=useState<Order[]>([]),[orderLoading,setOrderLoading]=useState(false);
 const [chat,setChat]=useState(false),[ask,setAsk]=useState(""),[messages,setMessages]=useState<ChatMessage[]>([]),[busy,setBusy]=useState(false),[chatBusy,setChatBusy]=useState(false),[chatError,setChatError]=useState("");
 const loadSeq=useRef(0),chatEnd=useRef<HTMLDivElement>(null),categoryMenu=useRef<HTMLDivElement>(null),categoryToggle=useRef<HTMLButtonElement>(null),accountMenu=useRef<HTMLDivElement>(null),accountToggle=useRef<HTMLButtonElement>(null);
 const [headerQuery,setHeaderQuery]=useState(""),[menuOpen,setMenuOpen]=useState(false),[accountOpen,setAccountOpen]=useState(false);
 const err=(e:unknown)=>setNotice(e instanceof Error?e.message:String(e));
 const manage=user?.role==="admin"||user?.role==="staff";
 const cartCount=cart.reduce((a,b)=>a+b.quantity,0), total=cart.reduce((n,x)=>n+x.p.price*x.quantity,0);
 const displayed=products.filter(p=>inBudget(p.price,price)&&(!onlyStock||stockOf(p)>0));
 function refresh(){
  const seq=++loadSeq.current;setLoading(true);setCatalogError("");
  api<Category[]>("/categories").then(c=>{if(seq===loadSeq.current)setCategories(c)}).catch(()=>{});
  api<Product[]>("/products?"+new URLSearchParams({q,sort,...(cat?{category_id:cat}:{})})).then(p=>{if(seq===loadSeq.current)setProducts(p)}).catch(e=>{if(seq===loadSeq.current)setCatalogError(e instanceof Error?e.message:String(e))}).finally(()=>{if(seq===loadSeq.current)setLoading(false)});
 }
 useEffect(()=>{refresh()},[q,cat,sort]);
 useEffect(()=>{setHeaderQuery(q)},[q]);
 useEffect(()=>{
  if(!menuOpen&&!accountOpen)return;
  const outside=(e:PointerEvent)=>{
   if(menuOpen&&!categoryMenu.current?.contains(e.target as Node))setMenuOpen(false);
   if(accountOpen&&!accountMenu.current?.contains(e.target as Node))setAccountOpen(false);
  };
  const escape=(e:KeyboardEvent)=>{
   if(e.key==="Escape"){
    if(menuOpen){setMenuOpen(false);categoryToggle.current?.focus()}
    if(accountOpen){setAccountOpen(false);accountToggle.current?.focus()}
   }
  };
  document.addEventListener("pointerdown",outside);document.addEventListener("keydown",escape);
  return()=>{document.removeEventListener("pointerdown",outside);document.removeEventListener("keydown",escape)};
 },[menuOpen,accountOpen]);
 useEffect(()=>{let alive=true;if(token)api<User>("/auth/me",token).then(u=>{if(alive)setUser(u)}).catch(()=>{if(alive){sessionStorage.removeItem("fashion-token");setToken(null);setUser(null)}});else setUser(null);return()=>{alive=false}},[token]);
 useEffect(()=>{if(!notice)return;const t=window.setTimeout(()=>setNotice(""),6500);return()=>window.clearTimeout(t)},[notice]);
 useEffect(()=>{let alive=true;if(page==="orders"&&token){setOrderLoading(true);api<Order[]>("/orders",token).then(o=>{if(alive)setOrders(o)}).catch(e=>{if(alive)err(e)}).finally(()=>{if(alive)setOrderLoading(false)})}return()=>{alive=false}},[page,token]);
 useEffect(()=>{if(chat)chatEnd.current?.scrollIntoView({block:"nearest",behavior:"smooth"})},[messages,chat,chatBusy,chatError]);
 useEffect(()=>{const listener=(e:KeyboardEvent)=>{if(e.key==="Escape"){if(auth)setAuth(null);else if(selected)setSelected(null);else setChat(false)}};window.addEventListener("keydown",listener);return()=>window.removeEventListener("keydown",listener)},[auth,selected]);
 function go(next:Page){setMenuOpen(false);setAccountOpen(false);setPage(next);window.scrollTo({top:0,behavior:"smooth"});if(next==="shop")refresh()}
 function scrollToCatalog(){setPage("shop");window.setTimeout(()=>document.getElementById("catalog")?.scrollIntoView({behavior:"smooth",block:"start"}),60)}
 function browse(id=""){setMenuOpen(false);setAccountOpen(false);setCat(id);setQ("");setHeaderQuery("");setPrice("all");setOnlyStock(false);scrollToCatalog()}
 function searchCatalog(value:string){setMenuOpen(false);setAccountOpen(false);setQ(value.trim());setHeaderQuery(value.trim());setCat("");setSort("new");setPrice("all");setOnlyStock(false);scrollToCatalog()}
 function home(){setCat("");setQ("");setHeaderQuery("");setPrice("all");setOnlyStock(false);go("shop")}
 function open(p:Product){setSelected(p);setVariant(p.variants.find(v=>v.stock>0)?.id||0);setQuantity(1)}
 function logout(){setAccountOpen(false);sessionStorage.removeItem("fashion-token");setToken(null);setUser(null);setPage("shop");setCart([]);setMessages([]);setChatError("")}
 async function login(e:FormEvent<HTMLFormElement>){
  e.preventDefault();const f=new FormData(e.currentTarget);setBusy(true);
  try{if(auth==="register")await api("/auth/register",null,json("POST",{email:f.get("email"),password:f.get("password"),full_name:f.get("name")}));
   const body=new URLSearchParams({username:String(f.get("email")),password:String(f.get("password"))});
   const r=await api<{access_token:string}>("/auth/login",null,{method:"POST",body});sessionStorage.setItem("fashion-token",r.access_token);setToken(r.access_token);setAuth(null);setNotice("Đăng nhập thành công.");
  }catch(e){err(e)}finally{setBusy(false)}
 }
 const chosen=selected?.variants.find(x=>x.id===variant);
 const selectedColors=selected?Array.from(new Set(selected.variants.map(v=>v.color))):[];
 const visibleVariants=selected?.variants.filter(v=>!chosen||v.color===chosen.color)||[];
 function selectVariant(v:Variant){setVariant(v.id);setQuantity(1)}
 function add(){
  if(!selected||!chosen||chosen.stock<1||manage)return;
  const old=cart.find(x=>x.v.id===chosen.id);const limit=Math.min(chosen.stock,50);
  if((old?.quantity||0)+quantity>limit){setNotice("Số lượng trong giỏ đã đạt giới hạn tồn kho.");return}
  setCart(x=>old?x.map(y=>y.v.id===chosen.id?{...y,quantity:y.quantity+quantity}:y):[...x,{p:selected,v:chosen,quantity}]);
  setSelected(null);setNotice("Đã thêm vào giỏ hàng.")
 }
 async function checkout(e:FormEvent<HTMLFormElement>){
  e.preventDefault();if(!token){setAuth("login");return}const f=new FormData(e.currentTarget);setBusy(true);
  try{const o=await api<Order>("/orders",token,json("POST",{recipient:f.get("recipient"),phone:f.get("phone"),address:f.get("address"),items:cart.map(x=>({variant_id:x.v.id,quantity:x.quantity}))}));setCart([]);setNotice("Đặt hàng thành công #"+o.id);go("orders");refresh()}catch(e){err(e)}finally{setBusy(false)}
 }
 async function send(question:string){
  const value=question.trim();if(!value||chatBusy)return;if(!token){setAsk(value);setAuth("login");return}
  setChatBusy(true);setChatError("");setAsk("");
  try{const r=await api<{answer:string,products:Product[]}>("/chat",token,json("POST",{question:value}));setMessages(m=>[...m,{q:value,a:r.answer,picks:r.products}])}
  catch(e){setChatError(e instanceof Error?e.message:String(e));setAsk(value)}finally{setChatBusy(false)}
 }
 async function cancelOrder(o:Order){if(!confirm("Hủy đơn hàng #"+o.id+"?"))return;try{const updated=await api<Order>("/orders/"+o.id,token,json("PATCH",{status:"cancelled"}));setOrders(a=>a.map(x=>x.id===o.id?updated:x));refresh()}catch(e){err(e)}}
 return <>
  <header className="site-header unified-header">
   <div className="unified-header-inner">
    <button className="header-brand" onClick={home} aria-label="Mộc Studio - trang chủ">
     <img src="/brand-mark.png" alt=""/>
     <span className="header-brand-lockup"><strong>MỘC<span>.</span></strong><small>STUDIO</small></span>
    </button>
    <nav className="shop-nav-links" aria-label="Điều hướng mua sắm">
     <button className="shop-nav-link new-arrivals" onClick={()=>{setSort("new");browse()}}>Hàng mới</button>
     <div className="category-menu" ref={categoryMenu}>
      <button ref={categoryToggle} className="shop-nav-link category-toggle" type="button" aria-expanded={menuOpen} aria-controls="shop-categories" onClick={()=>{setAccountOpen(false);setMenuOpen(x=>!x)}}>Quần áo <span className="nav-chevron" aria-hidden="true"/></button>
      <div id="shop-categories" className="category-dropdown" hidden={!menuOpen}>
       <button onClick={()=>browse()}>Tất cả sản phẩm</button>
       <button className="mobile-new" onClick={()=>{setSort("new");browse()}}>Hàng mới</button>
       {categories.map(c=><button key={c.id} onClick={()=>browse(String(c.id))}>{c.name}</button>)}
      </div>
     </div>
     {categories.slice(0,4).map((c,i)=><button key={c.id} className={"shop-nav-link quick-category quick-category-"+i+(page==="shop"&&cat===String(c.id)?" selected-category":"")} onClick={()=>browse(String(c.id))} title={c.name}>{c.name}</button>)}
    </nav>
    <form className="header-search" role="search" onSubmit={e=>{e.preventDefault();searchCatalog(headerQuery)}}>
     <button className="search-submit" type="submit" aria-label="Tìm kiếm"><span className="search-icon" aria-hidden="true"/></button>
     <input type="search" aria-label="Tìm sản phẩm" placeholder="Bạn đang muốn tìm kiếm gì?" maxLength={100} value={headerQuery} onChange={e=>setHeaderQuery(e.target.value)}/>
     {headerQuery&&<button type="button" className="search-clear" aria-label="Xóa từ khóa tìm kiếm" onClick={()=>{setHeaderQuery("");if(q)searchCatalog("")}}>×</button>}
    </form>
    <button className="nav-cart" aria-label={"Giỏ hàng "+cartCount} onClick={()=>go("cart")}><img src="/cart-icon.png" alt=""/><span className="nav-cart-count">{cartCount}</span><span className="nav-cart-label">Giỏ hàng</span></button>
    <div className="account-menu" ref={accountMenu}>
     {user?<>
      <button ref={accountToggle} type="button" className="account-toggle" aria-label={"Tài khoản "+user.full_name} title={user.full_name} aria-expanded={accountOpen} aria-controls="account-dropdown" onClick={()=>{setMenuOpen(false);setAccountOpen(x=>!x)}}>
       <span className="account-icon" aria-hidden="true"/><span className="account-name">{user.full_name}</span><span className="nav-chevron" aria-hidden="true"/>
      </button>
      <div id="account-dropdown" className="account-dropdown" hidden={!accountOpen}>
       <div className="account-summary"><strong>{user.full_name}</strong><small>{user.role==="admin"?"Quản trị viên":user.role==="staff"?"Nhân viên":"Khách hàng"}</small></div>
       <button className={page==="shop"?"current-menu-item":""} onClick={home}>Cửa hàng</button>
       <button className={page==="orders"?"current-menu-item":""} onClick={()=>go("orders")}>Đơn hàng</button>
       {manage&&<button className={page==="manage"?"current-menu-item":""} onClick={()=>go("manage")}>Quản trị</button>}
       <button className="logout-menu" onClick={logout}>Đăng xuất</button>
      </div>
     </>:<button className="account-toggle" onClick={()=>{setMenuOpen(false);setAuth("login")}} aria-label="Đăng nhập" title="Đăng nhập"><span className="account-icon" aria-hidden="true"/><span className="account-name">Đăng nhập</span></button>}
    </div>
   </div>
  </header>
  {notice&&<div className="toast" role="status"><span>{notice}</span><button aria-label="Đóng thông báo" onClick={()=>setNotice("")}>×</button></div>}
  <main className={page==="manage"?"management-main":""}>
   {page==="shop"&&<>
    <section className="hero" aria-label="Bộ sưu tập Mộc Studio">
     <div className="hero-copy">
      <p className="eyebrow">MỘC STUDIO · BỘ SƯU TẬP HẰNG NGÀY</p>
      <h1>Đẹp theo<br/><em>cách riêng.</em></h1>
      <p>Những món đồ dễ phối, form dáng đơn giản và màu sắc thanh lịch cho từng ngày của bạn.</p>
      <div className="hero-actions"><button className="dark" onClick={()=>browse()}>Khám phá sản phẩm <span aria-hidden="true">↗</span></button><button className="subtle-link" onClick={()=>setChat(true)}>Nhờ tư vấn phối đồ</button></div>
     </div>
     <div className="hero-visual"><img src="/images/editorial-hero.webp" alt="Ảnh thời trang minh họa hai người mặc trang phục trung tính và áo khoác denim" fetchPriority="high"/><div className="photo-caption">MỘC STUDIO / ẢNH MINH HỌA</div></div>
    </section>
    <section className="category-section">
     <div className="section-heading"><div><h2>Mua theo danh mục</h2><p>Chọn nhóm trang phục bạn đang tìm.</p></div><button className="subtle-link" onClick={()=>browse()}>Xem tất cả →</button></div>
     <div className="category-grid">{categories.map(c=><button className="category-card" key={c.id} onClick={()=>browse(String(c.id))}>{categoryImages[c.name]?<img alt="" src={"/images/"+categoryImages[c.name]+".webp"} loading="lazy"/>:<div className="category-fallback">MỘC.</div>}<span>{c.name} <b aria-hidden="true">↗</b></span></button>)}</div>
    </section>
    <section id="catalog" className="catalog-section">
     <div className="section-heading"><div><h2>{q?"Kết quả tìm kiếm":"Sản phẩm"}</h2><p>{loading?"Đang tải danh mục…":displayed.length+" sản phẩm"+(q?" cho “"+q+"”":"")}</p></div>{q&&<button className="subtle-link" onClick={()=>searchCatalog("")}>Xóa từ khóa ×</button>}</div>
     <div className="filter-bar"><div className="chips"><button className={!cat?"active":""} onClick={()=>setCat("")}>Tất cả</button>{categories.map(c=><button className={cat===String(c.id)?"active":""} key={c.id} onClick={()=>setCat(String(c.id))}>{c.name}</button>)}</div><div className="filters"><select aria-label="Khoảng giá" value={price} onChange={e=>setPrice(e.target.value)}>{prices.map(x=><option key={x.value} value={x.value}>{x.label}</option>)}</select><select aria-label="Sắp xếp sản phẩm" value={sort} onChange={e=>setSort(e.target.value)}><option value="new">Mới nhất</option><option value="price-asc">Giá tăng dần</option><option value="price-desc">Giá giảm dần</option></select><label className="stock-check"><input type="checkbox" checked={onlyStock} onChange={e=>setOnlyStock(e.target.checked)}/> Còn hàng</label></div></div>
     {catalogError?<div className="empty-state"><h3>Không tải được sản phẩm</h3><p>{catalogError}</p><button onClick={refresh}>Thử lại</button></div>:loading?<div className="grid skeleton-grid" aria-label="Đang tải sản phẩm">{Array.from({length:6},(_,i)=><div key={i} className="skeleton"><div/><span/><span/></div>)}</div>:<><div className="grid">{displayed.map(p=><button className="product" key={p.id} onClick={()=>open(p)}><div className="product-image-slot"><Photo p={p} showDemo/><span className={"stock-badge"+(stockOf(p)?"":" sold-out")}>{stockOf(p)?"Còn hàng":"Hết hàng"}</span><span className="product-quick">Xem chi tiết ↗</span></div><div className="product-info"><small>{p.category}</small><b>{p.name}</b><strong>{money(p.price)}</strong><div className="swatch-row">{Array.from(new Set(p.variants.map(v=>v.color))).slice(0,4).map(c=><span className="swatch" key={c} title={c} style={{background:colorSwatches[c]||"#c5c3b8"}}/>)}<span>{Array.from(new Set(p.variants.map(v=>v.size))).join(" · ")}</span></div></div></button>)}</div>{!displayed.length&&<div className="empty-state"><h3>Chưa tìm thấy sản phẩm</h3><p>Hãy thử tên khác hoặc bỏ một số bộ lọc.</p><button onClick={()=>{setQ("");setHeaderQuery("");setCat("");setPrice("all");setOnlyStock(false)}}>Xóa bộ lọc</button></div>}</>}
    </section>
    <section className="style-banner"><div><h2>Cần một chút cảm hứng?</h2><p>Hỏi về cách phối trang phục, ngân sách, size và sản phẩm đang có.</p></div><button className="dark" onClick={()=>setChat(true)}>Bắt đầu tư vấn ↗</button></section>
   </>}
   {page==="cart"&&<section className="inner-page"><button className="subtle-link back-link" onClick={()=>go("shop")}>← Tiếp tục mua sắm</button><div className="section-heading"><div><h1>Giỏ hàng</h1><p>{cartCount} sản phẩm trong giỏ</p></div></div>{cart.length?<div className="checkout"><div className="cart-list">{cart.map(x=><article className="cart-row" key={x.v.id}><Photo p={x.p}/><div className="cart-details"><b>{x.p.name}</b><span>{x.v.color} / {x.v.size}</span><strong>{money(x.p.price)}</strong><div className="stepper"><button aria-label="Giảm số lượng" disabled={x.quantity<=1} onClick={()=>setCart(c=>c.map(y=>y.v.id===x.v.id?{...y,quantity:y.quantity-1}:y))}>−</button><span>{x.quantity}</span><button aria-label="Tăng số lượng" disabled={x.quantity>=Math.min(50,x.v.stock)} onClick={()=>setCart(c=>c.map(y=>y.v.id===x.v.id?{...y,quantity:y.quantity+1}:y))}>+</button></div></div><div className="cart-line-total"><b>{money(x.p.price*x.quantity)}</b><button className="text-button" onClick={()=>setCart(c=>c.filter(y=>y.v.id!==x.v.id))}>Xóa</button></div></article>)}</div><form className="panel checkout-form" onSubmit={checkout}><h2>Thông tin giao hàng</h2><label>Người nhận<input name="recipient" required defaultValue={user?.full_name} autoComplete="name"/></label><label>Số điện thoại<input name="phone" required minLength={7} maxLength={30} type="tel" autoComplete="tel"/></label><label>Địa chỉ<textarea name="address" required minLength={5} autoComplete="street-address"/></label><div className="order-summary"><span>Tiền sản phẩm</span><b>{money(total)}</b></div><div className="payment-method"><b>Thanh toán khi nhận hàng (COD)</b><p>Kiểm tra tổng tiền tại bước đặt hàng.</p></div><button className="dark full-width" disabled={!cart.length||busy||!!manage}>{busy?"Đang đặt hàng…":"Xác nhận đặt hàng"}</button>{manage&&<p className="hint">Hãy dùng tài khoản khách hàng để đặt hàng.</p>}</form></div>:<div className="empty-state"><h2>Giỏ hàng đang trống</h2><p>Khám phá bộ sưu tập và chọn sản phẩm phù hợp với bạn.</p><button className="dark" onClick={()=>go("shop")}>Mua sắm ngay</button></div>}</section>}
   {page==="orders"&&<section className="inner-page"><div className="section-heading"><div><h1>Đơn hàng của bạn</h1><p>Theo dõi đơn và trạng thái giao hàng.</p></div></div>{orderLoading?<p>Đang tải đơn hàng…</p>:orders.map(o=><article className="panel order-card" key={o.id}><div className="heading"><div><b>Đơn #{o.id}</b><p className="hint">{new Date(o.created_at).toLocaleString("vi-VN")} · {o.recipient}</p></div><span className={"status-pill status-"+o.status}>{statusLabel[o.status]}</span></div><div className="order-items">{o.items.map((x,i)=><div key={i}><span>{x.title} × {x.quantity}</span><b>{money(x.unit_price*x.quantity)}</b></div>)}</div><div className="heading order-total"><strong>Tổng: {money(o.total)}</strong>{o.status==="pending"&&!manage&&<button onClick={()=>cancelOrder(o)}>Hủy đơn</button>}</div></article>)}{!orders.length&&!orderLoading&&<div className="empty-state"><h3>Chưa có đơn hàng</h3><button onClick={()=>go("shop")}>Quay lại cửa hàng</button></div>}</section>}
   {page==="manage"&&manage&&token&&user&&<Admin token={token} user={user} onError={err}/>}
  </main>
  <footer><div><button className="wordmark footer-brand" onClick={()=>go("shop")}>MỘC<span>.</span><small>STUDIO</small></button><p>Trang phục tối giản cho cuộc sống hằng ngày.</p></div><div className="footer-links"><button onClick={()=>browse()}>Cửa hàng</button><button onClick={()=>{if(user)go("orders");else setAuth("login")}}>Đơn hàng</button><button onClick={()=>setChat(true)}>Tư vấn thời trang</button></div><small>FashionShop · Mộc Studio</small></footer>
  {selected&&<div className="overlay" onClick={()=>setSelected(null)}><article className="modal product-modal" role="dialog" aria-modal="true" aria-label={selected.name} onClick={e=>e.stopPropagation()}><button className="close" aria-label="Đóng chi tiết" onClick={()=>setSelected(null)}>×</button><Photo p={selected} showDemo priority/><div className="detail-copy"><p className="eyebrow">{selected.category}</p><h2>{selected.name}</h2><h3 className="detail-price">{money(selected.price)}</h3><p className="description">{selected.description}</p><div className="detail-divider"/><b>Màu sắc {chosen?"· "+chosen.color:""}</b><div className="variant-buttons">{selectedColors.map(c=><button key={c} className={chosen?.color===c?"active":""} disabled={!selected.variants.some(v=>v.color===c&&v.stock>0)} onClick={()=>{const first=selected.variants.find(v=>v.color===c&&v.stock>0);if(first)selectVariant(first)}}><span className="swatch" style={{background:colorSwatches[c]||"#b5b3ac"}}/>{c}</button>)}</div><b>Kích thước {chosen?"· "+chosen.size:""}</b><div className="variant-buttons sizes">{visibleVariants.map(v=><button key={v.id} className={chosen?.id===v.id?"active":""} disabled={!v.stock} onClick={()=>selectVariant(v)}>{v.size}</button>)}</div><p className="hint">{chosen&&chosen.stock>0?"Còn "+chosen.stock+" sản phẩm của biến thể đã chọn":"Biến thể chưa có hàng"}</p><div className="buy-actions"><div className="stepper"><button aria-label="Giảm số lượng" disabled={quantity<=1} onClick={()=>setQuantity(n=>n-1)}>−</button><span>{quantity}</span><button aria-label="Tăng số lượng" disabled={!chosen||quantity>=Math.min(chosen.stock,50)} onClick={()=>setQuantity(n=>n+1)}>+</button></div><button className="dark" disabled={!chosen||!chosen.stock||!!manage} onClick={add}>Thêm vào giỏ hàng</button></div><button className="subtle-link" onClick={()=>{setAsk("Tư vấn cách chọn size cho "+selected.name);setSelected(null);setChat(true)}}>Hỏi tư vấn về sản phẩm này →</button></div></article></div>}
  {auth&&<div className="overlay" onClick={()=>setAuth(null)}><form className="modal auth" onClick={e=>e.stopPropagation()} onSubmit={login}><button className="close" aria-label="Đóng" type="button" onClick={()=>setAuth(null)}>×</button><div className="auth-logo">MỘC.</div><h2>{auth==="login"?"Chào mừng trở lại":"Tạo tài khoản"}</h2><p>{auth==="login"?"Đăng nhập để mua hàng và xem đơn của bạn.":"Đăng ký tài khoản khách hàng Mộc Studio."}</p>{auth==="register"&&<label>Họ tên<input name="name" required autoComplete="name"/></label>}<label>Email<input type="email" name="email" autoComplete="email" required/></label><label>Mật khẩu<input type="password" name="password" autoComplete={auth==="register"?"new-password":"current-password"} required minLength={auth==="register"?12:1} maxLength={128}/></label><button className="dark full-width" disabled={busy}>{busy?"Đang xử lý…":auth==="login"?"Đăng nhập":"Đăng ký"}</button><button className="text-button full-width" type="button" onClick={()=>setAuth(auth==="login"?"register":"login")}>{auth==="login"?"Chưa có tài khoản? Đăng ký":"Đã có tài khoản? Đăng nhập"}</button></form></div>}
  <button className="chat-toggle" onClick={()=>setChat(!chat)} aria-expanded={chat}><span className="chat-icon" aria-hidden="true">{chat?"×":"•••"}</span>{chat?"Đóng":"Tư vấn thời trang"}</button>
  {chat&&<aside className="chat" aria-label="Tư vấn thời trang"><div className="chat-header"><div className="chat-avatar">M.</div><div><b>Tư vấn Mộc Studio</b><span>Trợ lý mua sắm</span></div><button aria-label="Đóng tư vấn" onClick={()=>setChat(false)}>×</button></div><div className="messages" aria-live="polite"><div className="welcome-message"><p>Chào bạn! Hôm nay bạn muốn tìm trang phục nào?</p>{!messages.length&&<div className="prompt-options">{promptOptions.map(s=><button key={s} disabled={chatBusy} onClick={()=>send(s)}>{s} ↗</button>)}</div>}</div>{messages.map((m,i)=><div className="chat-turn" key={i}><p className="bubble question">{m.q}</p><p className="bubble answer">{m.a}</p>{m.picks.length>0&&<div className="suggestions"><small>Sản phẩm tham khảo từ danh mục</small>{m.picks.slice(0,3).map(p=><button className="suggestion" onClick={()=>open(p)} key={p.id}><Photo p={p}/><span><b>{p.name}</b><small>{money(p.price)}</small></span><span>↗</span></button>)}</div>}</div>)}{chatBusy&&<p className="bubble answer typing">Đang soạn câu trả lời…</p>}{chatError&&<p className="chat-error">{chatError}</p>}<div ref={chatEnd}/></div><form className="chat-form" onSubmit={e=>{e.preventDefault();void send(ask)}}><input aria-label="Câu hỏi tư vấn" value={ask} onChange={e=>setAsk(e.target.value)} maxLength={600} placeholder="Hỏi về sản phẩm, size, ngân sách…" required/><button className="dark" disabled={chatBusy||!ask.trim()}>{chatBusy?"…":"Gửi"}</button></form><div className="chat-note">Tư vấn có thể chưa chính xác. Hãy đối chiếu thông tin sản phẩm.</div>{!token&&<div className="chat-login"><button onClick={()=>setAuth("login")}>Đăng nhập để gửi câu hỏi</button></div>}</aside>}
 </>
}
