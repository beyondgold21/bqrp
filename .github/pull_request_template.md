## Summary

<!-- What does this PR change, and why? Link the issue it addresses. -->

Related issue: #

## Type of change

- [ ] Draft text (`bips/`) — design or specification change
- [ ] Documentation / community process
- [ ] Reference prototype code
- [ ] Tests / test vectors
- [ ] CI / repository tooling

## Design-review checklist (draft changes)

- [ ] Prior art cited with primary links, authors, and dates (BIP-360,
      BIP-361, PACTs, BQP, ES8, Waystone, Hourglass / rate-limit
      proposals, BitMEX canary, or other relevant work), with the delta
      from existing proposals explained and novelty claims narrowed
- [ ] Threat model stated (Q1/Q2/Q3 attacker capability, secret vs public
      break)
- [ ] Provisional parameters marked as provisional, with trade-offs
- [ ] No overstated claims: drafts remain unnumbered research proposals;
      "lossless" means balance-preserving before fees and costs, only for
      qualifying owners; coins with no qualifying proof presented are
      dormant (T5: legacy spend frozen, a later qualifying proof may
      claim, never reallocated); v2 core is direct anchors only, with
      batching as future research and no standalone legacy-key
      revocation; no soft-fork compatibility is claimed unless proven
- [ ] Quantitative claims cite a dated source

## Code checklist (prototype changes)

- [ ] Tests added or updated, including negative cases where relevant
      (forgery, replay, redirection, double-claim)
- [ ] `python -m unittest discover -s tests -v` passes locally
- [ ] `python -m compileall -q src tests examples` passes locally
- [ ] No hand-rolled cryptography; illustrative constructions are labeled
- [ ] No real keys, seeds, or mainnet data anywhere in the change

## Notes for reviewers

<!-- Anything reviewers should look at first, open questions, or
     alternatives you considered and rejected. -->
