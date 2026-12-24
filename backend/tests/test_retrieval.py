"""Local deterministic tests. Fake embeddings test retrieval/cache without downloading weights."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from app.services.retrieval import (
    parse_constraints, price_constraints, candidates_for, context_for, rank,
)
from app.services.embeddings import EmbeddingIndex, LocalEmbedder, DIM

def prod(id, name, category, description, price, variants, active=True):
    return dict(id=id,name=name,category=category,description=description,price=price,
                variants=[dict(id=id*100+i,size=size,color=color,stock=stock)
                          for i,(size,color,stock) in enumerate(variants)],
                active=active,image="",category_id=1)

PRODUCTS=[
    prod(1,"Sơ mi linen","Áo","Thanh lịch, công sở, lịch sự.",350000,[("M","Trắng",3),("L","Đen",2)]),
    prod(2,"Áo chạy bộ","Áo","Thể thao, gym, thấm mồ hôi.",220000,[("M","Đen",5),("L","Trắng",0)]),
    prod(3,"Áo khoác dạ","Áo khoác","Ấm áp mùa đông.",500000,[("M","Đen",1)]),
    prod(4,"Quần tây","Quần","Công sở.",300000,[("M","Đen",0)]),
    prod(5,"Áo polo ẩn","Áo","Không được bán.",190000,[("M","Trắng",8)],False),
    prod(6,"Áo thun cotton","Áo","Thoải mái, mặc hằng ngày.",300000,[("S","Trắng",1),("M","Đen",1)]),
]

class FakeIndex:
    def scores(self,q,ps):
        return [0.91 if p["id"]==1 else 0.61 for p in ps]

class FakeEmbedder:
    key="fake-v1"
    def __init__(self):
        self.calls=[]
    def encode(self,texts,*,query=False):
        self.calls.append((query,list(texts)))
        vectors=np.zeros((len(texts),DIM),dtype=np.float32)
        for i,t in enumerate(texts):
            vectors[i,0 if "linen" in t.lower() else 1]=1.0
        return vectors

class RetrievalTests(unittest.TestCase):
    def test_money_formats_and_boundaries(self):
        for q,expected in [
            ("dưới 300k",(None,299999,None)),
            ("tối đa 300.000đ",(None,300000,None)),
            ("không quá 1,2 triệu",(None,1200000,None)),
            ("từ 200k đến 400k",(200000,400000,None)),
            ("200-400k",(200000,400000,None)),
            ("trên 500 nghìn",(500001,None,None)),
            ("400k trở xuống",(None,400000,None)),
            ("ngân sách 500k",(None,500000,None)),
            ("tầm 400k",(None,None,400000)),
            ("size 30",(None,None,None)),
            ("không dưới 200k",(200000,None,None)),
        ]:
            self.assertEqual(price_constraints(q),expected,q)

    def test_budget_size_color_and_same_variant(self):
        c=parse_constraints("Áo màu trắng size M dưới 400k",PRODUCTS)
        self.assertEqual([p["id"] for p in candidates_for(PRODUCTS,c)],[1])
        ctx=context_for([PRODUCTS[0]],c)
        self.assertEqual(ctx[0]["variants"],["M/Trắng (còn 3)"])
        self.assertEqual(ctx[0]["price"],350000)
        # Product 6 has M in black and S in white: do not combine their stock.
        self.assertNotIn(6,[p["id"] for p in candidates_for(PRODUCTS,c)])

    def test_range_not_black_color(self):
        for q in ("áo từ 200k đến 400k","ao tu 200k den 400k"):
            c=parse_constraints(q,PRODUCTS)
            self.assertFalse(c.colors)
            self.assertEqual({p["id"] for p in candidates_for(PRODUCTS,c)},{1,2,6})

    def test_hidden_soldout_and_exact_name(self):
        p,c,n=rank("Quần tây còn hàng không?",PRODUCTS,FakeIndex())
        self.assertEqual(p,[])
        self.assertTrue(c.hard)
        p,_,_=rank("Áo màu tím size M",PRODUCTS,FakeIndex())
        self.assertEqual(p,[])
        p,_,_=rank("Áo khoác giá dưới 500k",PRODUCTS,FakeIndex())
        self.assertEqual(p,[])
        p,_,_=rank("Mặc gì cho đẹp?",PRODUCTS,FakeIndex())
        self.assertNotIn(4,[x["id"] for x in p])
        self.assertNotIn(5,[x["id"] for x in p])

    def test_semantic_signal_without_exact_words(self):
        p,c,n=rank("Mặc gì đến văn phòng?",PRODUCTS,FakeIndex())
        self.assertEqual(p[0]["id"],1)
        self.assertFalse(c.hard)
        self.assertEqual(n,4)

    def test_outfit_not_wrong_color_filter(self):
        c=parse_constraints("Áo gì phối với quần đen?",PRODUCTS)
        self.assertFalse(c.colors)
        self.assertFalse(c.category_names)

    def test_new_product_not_limited_to_500(self):
        # Oldest product is still returned when it matches explicit constraints.
        more=[prod(i,"Áo cotton","Áo","Hằng ngày",600000,[("L","Đen",2)]) for i in range(7,520)]
        p,c,n=rank("Sơ mi linen size M",more+PRODUCTS,FakeIndex())
        self.assertEqual([x["id"] for x in p],[1])

    def test_e5_prefix_masked_mean_pooling_and_normalization(self):
        # Fake ONNX output: padding has huge values; it must not influence embeddings.
        import threading
        from types import SimpleNamespace
        captured=[]
        class FakeTokenizer:
            def encode_batch(self,texts):
                captured.extend(texts)
                return [SimpleNamespace(ids=[3,4,1],attention_mask=[1,1,0],type_ids=[0,0,0]) for _ in texts]
        class FakeSession:
            def run(self,names,feeds):
                self.feeds=feeds
                out=np.zeros((len(feeds["input_ids"]),3,DIM),np.float32)
                out[:,0,0]=2
                out[:,1,1]=2
                out[:,2,2]=10000
                return [out]
        model=LocalEmbedder.__new__(LocalEmbedder)
        model.np=np;model.tokenizer=FakeTokenizer();model.session=FakeSession()
        model.input_names={"input_ids","attention_mask"};model.output_name="last_hidden_state";model._lock=threading.RLock()
        vectors=model.encode(["áo đi làm"],query=True)
        self.assertEqual(captured,["query: áo đi làm"])
        self.assertAlmostEqual(float(vectors[0,0]),2**-0.5,places=5)
        self.assertAlmostEqual(float(vectors[0,1]),2**-0.5,places=5)
        self.assertEqual(float(vectors[0,2]),0.0)
        model.encode(["áo linen"],query=False)
        self.assertEqual(captured[-1],"passage: áo linen")

    def test_cache_reuses_vectors_and_reindexes_edits(self):
        import copy
        with TemporaryDirectory() as tmp:
            model=FakeEmbedder()
            path=Path(tmp)/"cache.sqlite3"
            idx=EmbeddingIndex(model,path)
            p=copy.deepcopy(PRODUCTS[0]); ps=[p]
            v=idx.vectors(ps)
            self.assertEqual(v.shape,(1,DIM))
            self.assertEqual(len(model.calls),1)
            idx.vectors(ps)
            self.assertEqual(len(model.calls),1)
            p["price"]=390000
            p["variants"][0]["stock"]=1
            idx.vectors(ps)
            self.assertEqual(len(model.calls),1)
            p["description"]="Mới, vải mỏng."
            idx.vectors(ps)
            self.assertEqual(len(model.calls),2)
            p["variants"].append(dict(id=999,size="XL",color="Hồng",stock=3))
            idx.vectors(ps)
            self.assertEqual(len(model.calls),3)
            # New index instance reuses the disk cache; new item is embedded once.
            idx2=EmbeddingIndex(model,path)
            idx2.vectors(ps+[PRODUCTS[2]])
            self.assertEqual(len(model.calls),4)
            self.assertEqual(len(model.calls[-1][1]),1)
            idx2.scores("linen",ps)
            self.assertTrue(model.calls[-1][0])
            idx2.vectors([],prune=True)
            idx2.vectors(ps)
            self.assertEqual(len(model.calls),6)

if __name__=="__main__":
    unittest.main()
