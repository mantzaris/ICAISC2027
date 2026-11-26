"""Infrastructure checks: reuse identical proposals without conflating changed inputs."""
import json
from types import SimpleNamespace
from study import model

def test_generation_cache_keys_and_duplicate_requests(tmp_path,monkeypatch):
    monkeypatch.setattr(model,"ROOT",tmp_path)
    generator=model.Generator.__new__(model.Generator)
    generator.manifest={"revision":"test-revision"}
    generator.calls=generator.tokens=generator.fresh_calls=generator.fresh_tokens=0
    generator.SamplingParams=lambda **kw:kw
    generator.GuidedDecodingParams=lambda **kw:kw
    class Tokenizer:
        def apply_chat_template(self,messages,**kw):return json.dumps(messages)
        def encode(self,text,**kw):return list(range(len(text)))
    class Engine:
        calls=0
        def generate(self,prompts,params,**kw):
            self.calls+=1
            return [SimpleNamespace(prompt_token_ids=[1,2],outputs=[SimpleNamespace(
                text='{"test":true}',finish_reason="stop",token_ids=[1,2,3])]) for p in prompts]
    generator.tokenizer=Tokenizer();generator.engine=Engine()
    messages=[{"role":"user","content":"same visible history"}]
    first=generator.generate([messages,messages],[3,3])
    assert generator.fresh_calls==1 and generator.engine.calls==1
    assert first[0]["text"]==first[1]["text"]
    assert not first[0]["served_from_cache"] and first[1]["served_from_cache"]
    second=generator.generate([messages],[3])
    assert second[0]["served_from_cache"] and generator.engine.calls==1
    third=generator.generate([messages],[4])
    assert not third[0]["served_from_cache"] and generator.engine.calls==2
    huge=generator.generate([[{"role":"user","content":"x"*8200}]],[3])
    assert huge[0]["finish_reason"]=="context_limit" and generator.engine.calls==2

def test_actor_grammar_limits_choices_to_available_domain_state():
    view={"domain":"real","reports":[{"id":"r1"}],"options":[{"id":0,"feasible":False},{"id":2,"feasible":True}]}
    schema=model.actor_schema(view,"agentic")
    assert schema["properties"]["select"]["enum"]==[-1,2]
    assert schema["properties"]["report_id"]["enum"]==["none","r1"]
    assert schema["properties"]["predicate"]["enum"]==["abstain","high_flow","low_flow"]
    assert model.actor_schema(view,"full")["properties"]["select"]["enum"]==[-1]
