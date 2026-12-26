package main

import (
 "strings"
 "testing"
)
func ciBool(v bool)*bool{return &v}
func ciFixture()(ciLock,ciContract,map[string]bool,map[string][]pipelineTask){
 lock:=ciLock{Schema:1,Layout:"local_snapshot",Components:[]ciLockComponent{
  {ID:"source",Version:"1.0.0",Contract:1,Files:map[string]string{"source.py":strings.Repeat("a",40)},Dependencies:map[string]string{}},
  {ID:"consumer",Version:"2.0.0",Contract:1,Files:map[string]string{"consumer.go":strings.Repeat("b",40)},Dependencies:map[string]string{"source":"1.0.0"}},
  {ID:"downstream",Version:"3.0.0",Contract:1,Files:map[string]string{"downstream.go":strings.Repeat("c",40)},Dependencies:map[string]string{"consumer":"2.0.0"}},
 }}
 for i:=range lock.Components{lock.Components[i].Source.Kind="local";lock.Components[i].Source.BaseCommit=strings.Repeat("a",40)}
 c:=ciContract{Schema:1,Scope:"diagnostic_only",ExecutionAuthorized:ciBool(false),FullCleanRequired:ciBool(true),OwnershipSource:"components.lock.json",UnknownChange:"full",FullWorkflows:[]string{"sdk.yml","engine.yml","weather-studio.yml"},Components:[]ciComponent{
  {ID:"source",Workflows:[]string{"sdk.yml"},Tasks:[]string{"materials"}},
  {ID:"consumer",Workflows:[]string{"engine.yml"},Tasks:[]string{"hero_blender"}},
  {ID:"downstream",Workflows:[]string{"engine.yml"},Tasks:[]string{"hero_godot","hero_compare","lighting_reference"}},
 },Research:ciResearch{ID:"weather",PathPrefix:"weather-studio/",Workflow:"weather-studio.yml"}}
 return lock,c,map[string]bool{"sdk.yml":true,"engine.yml":true,"weather-studio.yml":true},map[string][]pipelineTask{"review":impactFixture()}
}
func TestComponentImpactClosure(t *testing.T){
 l,c,w,p:=ciFixture()
 r,err:=ciBuildImpact(l,c,w,p,"review",[]string{"source.py","weather-studio/a.gd","unowned.txt","toolchain.lock.json"})
 if err!=nil||!r.ContractValid||r.Recommendation!="FULL"||len(r.FullWorkflows)!=3||len(r.AffectedComponents)!=3||len(r.KnownTaskHints)!=5||len(r.KnownWorkflowHints)!=3||!r.ResearchAffected||len(r.UnknownPaths)!=1||len(r.SharedPaths)!=1||r.ChangedOwners["source.py"]!="source"{t.Fatalf("bad component report: %+v %v",r,err)}
 for _,v:=range r.AffectedComponents{if v.Direct!=(v.ID=="source"){t.Fatalf("incorrect direct flag: %+v",v)}}
}
func TestComponentImpactWeatherIsNotProduction(t *testing.T){
 l,c,w,p:=ciFixture()
 r,err:=ciBuildImpact(l,c,w,p,"review",[]string{"weather-studio/new.gd"})
 if err!=nil||!r.ResearchAffected||len(r.AffectedComponents)!=0||len(r.KnownWorkflowHints)!=1||r.Recommendation!="FULL"{t.Fatalf("%+v %v",r,err)}
}
func TestComponentImpactFullEvenWithNoChanges(t *testing.T){
 l,c,w,p:=ciFixture();r,err:=ciBuildImpact(l,c,w,p,"review",nil)
 if err!=nil||r.Recommendation!="FULL"||!r.ContractValid||len(r.KnownWorkflowHints)!=0||len(r.FullWorkflows)!=3{t.Fatalf("%+v %v",r,err)}
}
func TestComponentContractInvalid(t *testing.T){
 cases:=[]struct{name string; mutate func(*ciLock,*ciContract,map[string]bool,map[string][]pipelineTask)}{
  {"allow skip",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.ExecutionAuthorized=ciBool(true)}},
  {"missing policy",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.FullCleanRequired=nil}},
  {"unknown path policy",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.UnknownChange="skip"}},
  {"unknown owner",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Components[0].ID="fake"}},
  {"duplicate owner",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Components=append(c.Components,c.Components[0])}},
  {"duplicate path",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){l.Components[1].Files["source.py"]=strings.Repeat("a",40)}},
  {"unsafe path",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){l.Components[1].Files["../escape"]=strings.Repeat("a",40)}},
  {"missing dependency",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){l.Components[1].Dependencies["fake"]="1.0.0"}},
  {"wrong version",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){l.Components[1].Dependencies["source"]="9.0.0"}},
  {"cycle",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){l.Components[0].Dependencies["downstream"]="3.0.0"}},
  {"unknown workflow",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Components[0].Workflows=[]string{"absent.yml"}}},
  {"new unlisted workflow",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){w["new.yml"]=true}},
  {"unknown task",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Components[0].Tasks=[]string{"fake"}}},
  {"uncovered task",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Components[2].Tasks=[]string{"hero_compare"}}},
  {"missing component",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Components=c.Components[:2]}},
  {"unsafe research path",func(l *ciLock,c *ciContract,w map[string]bool,p map[string][]pipelineTask){c.Research.PathPrefix="sdk/"}},
 }
 for _,tc:=range cases{t.Run(tc.name,func(t *testing.T){l,c,w,p:=ciFixture();tc.mutate(&l,&c,w,p);r,err:=ciBuildImpact(l,c,w,p,"review",nil);if err==nil||r.ContractValid||r.Recommendation!="FULL"{t.Fatalf("unsafe contract accepted: %+v %v",r,err)}})}
}
