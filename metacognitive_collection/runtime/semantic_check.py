import json
from src.model import GenerativeModel
from runtime.reference_checks import run_checks

def main():
    model=GenerativeModel()
    prompts=[model.chat([{'role':'user','content':q}]) for q in [
        'What is 2+2? Return only the number.',
        'What is 12*13? Return only the number.',
        'Reverse the word cat. Return only the result.',
        'A sensor reports the true binary state with probability 0.88. The state is 0. What is the probability that it reports 1? Return only the number.']]
    out=model.engine.generate(prompts,model.SamplingParams(temperature=0,max_tokens=32),use_tqdm=False)
    record={'checks':[o.outputs[0].text for o in out]}
    print(json.dumps(record),flush=True)
    (model.root/'runtime/semantic_check.json').write_text(json.dumps(record,indent=2)+'\n')
    data=model.build_likelihood_table('numeric')
    print(json.dumps([r for r in data['raw'] if r['condition'][0]==0 and r['condition'][3]=='nominal']),flush=True)
    run_checks(model)

if __name__=='__main__': main()
