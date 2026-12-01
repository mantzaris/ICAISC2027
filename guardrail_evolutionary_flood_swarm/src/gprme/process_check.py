"""Spawn-isolated local-context serialization check, NOT full fidelity validation.

Python 'spawn' deliberately avoids inheriting evaluator memory via OS fork.
Each process receives only JSON actor snapshots and holds its own local history.
The real RunPod-model/restart/4-8 body fidelity suite remains a separate gate.
"""
import json
import multiprocessing as mp
from .controllers import ClassicalController
from .schema import canonical, digest


def _actor(connection, agent_id):
    private_history=[]
    controller=ClassicalController()
    while True:
        message=connection.recv()
        if message is None: break
        request=json.loads(message)
        if request['agent']['id']!=agent_id:
            connection.send(canonical({'error':'cross-agent context'})); continue
        private_history.append(digest(request))
        result=controller.decide(request)
        connection.send(canonical({'plan':result,'context_hash':private_history[-1],
                                   'history_count':len(private_history),'agent_id':agent_id}))
    connection.close()


def check_contexts(contexts, timeout=10.):
    """Compare serialized local actor decisions with the same direct controller.

    Returns measured IPC equality, not service superiority or process-fault
    tolerance. Contexts must already be public actor projections.
    """
    ctx=mp.get_context('spawn')
    workers={}; reports=[]
    try:
        for context in contexts:
            aid=context['agent']['id']
            if aid not in workers:
                parent,child=ctx.Pipe()
                process=ctx.Process(target=_actor,args=(child,aid))
                process.start(); child.close()
                workers[aid]=(process,parent)
            process,pipe=workers[aid]
            pipe.send(canonical(context))
            if not pipe.poll(timeout): raise TimeoutError('actor IPC timeout')
            result=json.loads(pipe.recv())
            expected=ClassicalController().decide(json.loads(canonical(context)))
            reports.append({'agent_id':aid,'pid':process.pid,'context_hash':digest(context),
                            'plan_equal':result.get('plan')==expected,
                            'context_equal':result.get('context_hash')==digest(context),
                            'private_history_count':result.get('history_count')})
        return reports
    finally:
        for process,pipe in workers.values():
            try: pipe.send(None)
            except (BrokenPipeError,EOFError,OSError): pass
        for process,pipe in workers.values():
            process.join(timeout)
            if process.is_alive():
                process.terminate(); process.join(timeout)  # only child created here
            pipe.close()
