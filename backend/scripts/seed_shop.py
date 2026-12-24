from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Category,Product,Variant
def main():
    with SessionLocal() as db:
        if db.scalar(select(Product.id).limit(1)): print("Đã có sản phẩm; không ghi đè.");return
        groups={}
        for name in ["Áo","Quần","Váy","Áo khoác"]:
            c=db.scalar(select(Category).where(Category.name==name))
            if not c: c=Category(name=name);db.add(c);db.flush()
            groups[name]=c.id
        for name,cat,price,desc,color in [
            ("Áo thun cotton Essential","Áo",249000,"Cotton mềm, dáng regular mặc hằng ngày.","Kem"),
            ("Sơ mi linen relaxed","Áo",459000,"Chất linen thoáng, thích hợp đi làm hoặc đi chơi.","Trắng"),
            ("Quần jean straight","Quần",549000,"Ống đứng, denim xanh cổ điển.","Xanh denim"),
            ("Chân váy midi","Váy",399000,"Dáng chữ A, dễ phối áo sơ mi.","Đen"),
            ("Áo khoác denim","Áo khoác",679000,"Denim dáng rộng, dễ mặc nhiều mùa.","Xanh"),
            ("Quần tây suông","Quần",479000,"Dáng suông, phù hợp phong cách công sở.","Nâu")]:
            p=Product(name=name,category_id=groups[cat],description=desc,price=price);db.add(p);db.flush()
            for size in ["S","M","L","XL"]: db.add(Variant(product_id=p.id,size=size,color=color,stock=10))
        db.commit();print("Đã tạo sản phẩm minh họa.")
if __name__=="__main__": main()
