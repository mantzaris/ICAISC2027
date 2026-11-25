import torch


def sustained_recovery(loss,onset,threshold=.1):
    """Final confirmed low-error recovery within a common 36-epoch follow-up.

    Five-epoch mean Brier must remain <= threshold for three final consecutive
    windows and never relapse within follow-up. This is evaluator-only.
    """
    if not loss.is_cuda: raise RuntimeError('CUDA required')
    post=loss[onset:onset+36]
    if len(post)<7: return None,max(0,len(post)-1)
    smooth=post.unfold(0,5,1).mean(-1)
    bad=torch.nonzero(smooth>threshold).flatten()
    if not len(bad): return 0,len(post)-1
    last_bad=int(bad[-1].item())
    if len(smooth)-1-last_bad<3: return None,len(post)-1
    return last_bad+7,len(post)-1
