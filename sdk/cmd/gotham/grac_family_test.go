package main
import("context";"fmt";"sync/atomic";"testing";"time")
func TestFamilyPoolBounded(t *testing.T){
 var completed int32
 jobs:=[]familyJob{}
 for i:=0;i<8;i++{jobs=append(jobs,func(ctx context.Context)error{time.Sleep(10*time.Millisecond);atomic.AddInt32(&completed,1);return nil})}
 peak,e:=familyPool(context.Background(),2,jobs);if e!=nil||peak!=2||completed!=8{t.Fatal(peak,completed,e)}
 if _,e=familyPool(context.Background(),9,jobs);e==nil{t.Fatal("unbounded pool")}
}
func TestFamilyPoolFailure(t *testing.T){
 jobs:=[]familyJob{func(ctx context.Context)error{return fmt.Errorf("fail")},func(ctx context.Context)error{t.Error("scheduled after failure");return nil}}
 if _,e:=familyPool(context.Background(),1,jobs);e==nil{t.Fatal("missing failure")}
}
func TestFamilyRequest(t *testing.T){
 q:=familyRequest{Schema:1,Concept:"x",Catalog:"catalog",Assets:[]familyItem{{Name:"entry",Ref:"entry@1.0.0",Appearance:"appearance"},{Name:"window",Ref:"window@1.0.0",Appearance:"appearance2"}}}
 if e:=familyValidate(q);e!=nil{t.Fatal(e)}
 q.Assets[1].Name=q.Assets[0].Name;if e:=familyValidate(q);e==nil{t.Fatal("duplicate name allowed")}
 q.Assets[1].Name="window";q.Assets[1].Ref=q.Assets[0].Ref;if e:=familyValidate(q);e==nil{t.Fatal("duplicate ref allowed")}
}

func TestFamilySelect(t *testing.T){
 q:=familyRequest{Assets:[]familyItem{{Name:"entry",Ref:"entry@1"},{Name:"window",Ref:"window@1"}}}
 a,e:=familySelect(q,"window");if e!=nil||len(a.Assets)!=1||a.Assets[0].Name!="window"{t.Fatal(a,e)}
 a,e=familySelect(q,"window,entry");if e!=nil||a.Assets[0].Name!="entry"{t.Fatal(a,e)}
 for _,bad:=range []string{"","window,window","unknown","window,","../entry"}{if _,e:=familySelect(q,bad);e==nil{t.Fatal("accepted",bad)}}
 if len(q.Assets)!=2{t.Fatal("source mutated")}
}
