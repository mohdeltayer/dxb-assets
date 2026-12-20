# Wiring patch (not applied to main; applied only on Mohammad's yes)

The exact patch is wiring.patch (git apply, made against main at 17 Dec 2026 17:2xZ). Two call sites on main, each inert unless ops/cadence.json "cover_kit" is "enforce":

templates/render_job.py, end of run(), after the Reel and qc.json are written:

    try:
        sys.path.insert(0, os.path.join(ROOT, 'coverkit', 'integration')); import live as CK
        CK.render_check(job, out_path)            # shadow: writes <reel>-coverkit.json only
    except Exception as e: print(f'coverkit: {e}')   # never stops a render; enforce logs a fault (live cover stays)

templates/finalview.py, submit_gate(), before the final return:

    import live as CK
    ck, ckwhy = CK.post_check(sid, os.path.basename(video))
    if ck: return ck, ckwhy, None                 # shadow always returns 0

Until then the same checks run beside the live Reels from the branch (coverkit/integration/shadow_live.py).
