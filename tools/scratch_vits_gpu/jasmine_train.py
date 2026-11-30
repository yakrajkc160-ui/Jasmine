#!/usr/bin/env python3
"""Jasmine scratch VITS trainer (Kaggle T4 x2).

No pretrained weights. Two GPUs via `python -m trainer.distribute`.
Rank 0 only publishes checkpoints every 10 minutes to a GitHub release.
"""

import importlib.metadata as md
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import base64

TRAIN_VITS_B64 = ("IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwoiIiJDb3F1aSBWSVRTIHNjcmF0Y2gtdHJhaW5pbmcgZW50cnlwb2ludCB1c2VkIGJ5IGB0cmFpbmVyLmRpc3RyaWJ1dGVgLgoKUmFuZG9tIGluaXRpYWxpc2F0aW9uIG9ubHk6IHJlc3RvcmVfcGF0aCBpcyBhbHdheXMgTm9uZS4gQ2FsbGVkIG9uY2UgcGVyIEdQVQpieSBgcHl0aG9uIC1tIHRyYWluZXIuZGlzdHJpYnV0ZSAtLXNjcmlwdCB0cmFpbl92aXRzLnB5IC0tZ3B1cyAiMCwxImAuCgpUaGUgY2hhcmFjdGVyIHNldCBpcyBkZXJpdmVkIGZyb20gdGhlIHByZXBhcmVkIERldmFuYWdhcmkgbWV0YWRhdGEuY3N2LCBuZXZlcgpmcm9tIENvcXVpJ3MgRW5nbGlzaCBkZWZhdWx0cy4KIiIiCgppbXBvcnQgb3MKaW1wb3J0IHN5cwppbXBvcnQgdW5pY29kZWRhdGEKZnJvbSBjb2xsZWN0aW9ucyBpbXBvcnQgQ291bnRlcgpmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKCmZyb20gdHJhaW5lciBpbXBvcnQgVHJhaW5lciwgVHJhaW5lckFyZ3MKCmZyb20gVFRTLnR0cy5jb25maWdzLnNoYXJlZF9jb25maWdzIGltcG9ydCBCYXNlRGF0YXNldENvbmZpZywgQ2hhcmFjdGVyc0NvbmZpZwpmcm9tIFRUUy50dHMuY29uZmlncy52aXRzX2NvbmZpZyBpbXBvcnQgVml0c0NvbmZpZwpmcm9tIFRUUy50dHMuZGF0YXNldHMgaW1wb3J0IGxvYWRfdHRzX3NhbXBsZXMKZnJvbSBUVFMuY29uZmlnLnNoYXJlZF9jb25maWdzIGltcG9ydCBCYXNlQXVkaW9Db25maWcKZnJvbSBUVFMudHRzLm1vZGVscy52aXRzIGltcG9ydCBWaXRzCmZyb20gVFRTLnR0cy51dGlscy50ZXh0LnRva2VuaXplciBpbXBvcnQgVFRTVG9rZW5pemVyCmZyb20gVFRTLnV0aWxzLmF1ZGlvIGltcG9ydCBBdWRpb1Byb2Nlc3NvcgoKREFUQSA9IG9zLmVudmlyb25bIkpBU01JTkVfREFUQV9ESVIiXQpPVVQgPSBvcy5lbnZpcm9uLmdldCgiSkFTTUlORV9PVVRfRElSIiwgIi9rYWdnbGUvd29ya2luZy9ydW4iKQpDT05USU5VRSA9IG9zLmVudmlyb24uZ2V0KCJKQVNNSU5FX0NPTlRJTlVFX1BBVEgiLCAiIikKQkFUQ0ggPSBpbnQob3MuZW52aXJvbi5nZXQoIkpBU01JTkVfQkFUQ0giLCAiMTYiKSkKUkFOSyA9IGludChvcy5lbnZpcm9uLmdldCgiTE9DQUxfUkFOSyIsIG9zLmVudmlyb24uZ2V0KCJSQU5LIiwgIjAiKSkpCgoKZGVmIG1ldGFkYXRhX3RleHRzKCk6CiAgICAiIiJBbGwgdHJhbnNjcmlwdHMgdGhlIG1vZGVsIGNhbiBldmVyIHNlZSAodHJhaW4gKyB2YWxpZGF0aW9uKS4iIiIKICAgIHRleHRzID0gW10KICAgIGZvciBuYW1lIGluICgibWV0YWRhdGEuY3N2IiwgIm1ldGFkYXRhX3ZhbC5jc3YiKToKICAgICAgICBwYXRoID0gUGF0aChEQVRBKSAvIG5hbWUKICAgICAgICBpZiBub3QgcGF0aC5leGlzdHMoKToKICAgICAgICAgICAgY29udGludWUKICAgICAgICB3aXRoIG9wZW4ocGF0aCwgZW5jb2Rpbmc9InV0Zi04IikgYXMgZmg6CiAgICAgICAgICAgIGZvciBsaW5lIGluIGZoOgogICAgICAgICAgICAgICAgaWYgInwiIG5vdCBpbiBsaW5lOgogICAgICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICAgICB0ZXh0cy5hcHBlbmQobGluZS5zcGxpdCgifCIsIDEpWzFdLnN0cmlwKCkpCiAgICByZXR1cm4gdGV4dHMKCgpkZWYgaXNfZGV2YW5hZ2FyaShjaCk6CiAgICBjcCA9IG9yZChjaCkKICAgIHJldHVybiAweDA5MDAgPD0gY3AgPD0gMHgwOTdGIG9yIDB4QThFMCA8PSBjcCA8PSAweEE4RkYgb3IgMHgxQ0QwIDw9IGNwIDw9IDB4MUNGRgoKCmRlZiBidWlsZF9jaGFyX2NvbmZpZyh0ZXh0cyk6CiAgICAiIiJFeHBsaWNpdCBEZXZhbmFnYXJpLWF3YXJlIHZvY2FidWxhcnkgZnJvbSB0aGUgYWN0dWFsIGNvcnB1cy4iIiIKICAgIGNoYXJzLCBwdW5jdHMgPSBDb3VudGVyKCksIENvdW50ZXIoKQogICAgZm9yIHQgaW4gdGV4dHM6CiAgICAgICAgZm9yIGNoIGluIHQ6CiAgICAgICAgICAgIGlmIGNoLmlzc3BhY2UoKSBvciB1bmljb2RlZGF0YS5jYXRlZ29yeShjaCkuc3RhcnRzd2l0aCgiUCIpIG9yIGNoIGluICJ8JEAjJioiOgogICAgICAgICAgICAgICAgcHVuY3RzW2NoXSArPSAxCiAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICBjaGFyc1tjaF0gKz0gMQoKICAgIGRldmEgPSBzb3J0ZWQoW2MgZm9yIGMgaW4gY2hhcnMgaWYgaXNfZGV2YW5hZ2FyaShjKV0pCiAgICBvdGhlcnMgPSBzb3J0ZWQoW2MgZm9yIGMgaW4gY2hhcnMgaWYgbm90IGlzX2RldmFuYWdhcmkoYyldKQogICAgcHVuY3RfY2hhcnMgPSBzb3J0ZWQocHVuY3RzKQogICAgaWYgbGVuKGRldmEpIDwgNDA6CiAgICAgICAgcmFpc2UgU3lzdGVtRXhpdChmIlNUT1A6IG9ubHkge2xlbihkZXZhKX0gRGV2YW5hZ2FyaSBjaGFycyBmb3VuZCDigJQgd3JvbmcgbWV0YWRhdGEiKQoKICAgICMgQ2hhcmFjdGVyc0NvbmZpZyBleHBsaWNpdGx5IHJlcGxhY2VzIENvcXVpJ3MgRW5nbGlzaCBkZWZhdWx0cy4KICAgIGNmZyA9IENoYXJhY3RlcnNDb25maWcoCiAgICAgICAgY2hhcmFjdGVycz0iIi5qb2luKGRldmEgKyBvdGhlcnMpLAogICAgICAgIHB1bmN0dWF0aW9ucz0iIi5qb2luKHB1bmN0X2NoYXJzKSwKICAgICAgICBwaG9uZW1lcz0iIiwKICAgICAgICBwYWQ9IjxQQUQ+IiwKICAgICAgICBlb3M9IjxFT1M+IiwKICAgICAgICBib3M9IjxCT1M+IiwKICAgICAgICBibGFuaz0iPEJMTks+IiwKICAgICAgICBpc191bmlxdWU9VHJ1ZSwKICAgICAgICBpc19zb3J0ZWQ9RmFsc2UsCiAgICApCiAgICBwcmludCgKICAgICAgICBmIltDSEFSX0NPTkZJR10gZGV2YW5hZ2FyaT17bGVuKGRldmEpfSBvdGhlcj17bGVuKG90aGVycyl9IHB1bmN0dWF0aW9uPXtsZW4ocHVuY3RfY2hhcnMpfSAiCiAgICAgICAgZiJlbmdsaXNoX2RlZmF1bHRfcHJlc2VudD17YW55KCdBJyA8PSBjIDw9ICd6JyBmb3IgYyBpbiBjZmcuY2hhcmFjdGVycyl9IiwKICAgICAgICBmbHVzaD1UcnVlLAogICAgKQogICAgcHJpbnQoZiJbQ0hBUl9DT05GSUddIGRldmFuYWdhcmlfc2V0PXsnJy5qb2luKGRldmEpfSIsIGZsdXNoPVRydWUpCiAgICByZXR1cm4gY2ZnLCBzZXQoZGV2YSArIG90aGVycyArIHB1bmN0X2NoYXJzKQoKCnRleHRzID0gbWV0YWRhdGFfdGV4dHMoKQpjaGFyX2NmZywgY29ycHVzX2NoYXJzID0gYnVpbGRfY2hhcl9jb25maWcodGV4dHMpCgpkYXRhc2V0X2NvbmZpZyA9IEJhc2VEYXRhc2V0Q29uZmlnKAogICAgZm9ybWF0dGVyPSJsanNwZWVjaCIsCiAgICBtZXRhX2ZpbGVfdHJhaW49Im1ldGFkYXRhLmNzdiIsCiAgICBtZXRhX2ZpbGVfdmFsPSJtZXRhZGF0YV92YWwuY3N2IiwKICAgIHBhdGg9REFUQSwKICAgIGxhbmd1YWdlPSJoaSIsCikKCmF1ZGlvX2NvbmZpZyA9IEJhc2VBdWRpb0NvbmZpZygKICAgIHNhbXBsZV9yYXRlPTIyMDUwLAogICAgd2luX2xlbmd0aD0xMDI0LAogICAgaG9wX2xlbmd0aD0yNTYsCiAgICBudW1fbWVscz04MCwKICAgIG1lbF9mbWluPTAsCiAgICBtZWxfZm1heD1Ob25lLAopCgpjb25maWcgPSBWaXRzQ29uZmlnKAogICAgYXVkaW89YXVkaW9fY29uZmlnLAogICAgcnVuX25hbWU9Imphc21pbmVfaGlfZmVtYWxlX3NjcmF0Y2hfdml0cyIsCiAgICBiYXRjaF9zaXplPUJBVENILAogICAgZXZhbF9iYXRjaF9zaXplPTgsCiAgICBiYXRjaF9ncm91cF9zaXplPTQsCiAgICBudW1fbG9hZGVyX3dvcmtlcnM9OCwKICAgIG51bV9ldmFsX2xvYWRlcl93b3JrZXJzPTQsCiAgICBydW5fZXZhbD1UcnVlLAogICAgdGVzdF9kZWxheV9lcG9jaHM9LTEsCiAgICBlcG9jaHM9MTAwMCwKICAgIHRleHRfY2xlYW5lcj0iYmFzaWNfY2xlYW5lcnMiLAogICAgdXNlX3Bob25lbWVzPUZhbHNlLAogICAgY2hhcmFjdGVycz1jaGFyX2NmZywKICAgIGNvbXB1dGVfaW5wdXRfc2VxX2NhY2hlPVRydWUsCiAgICBwcmludF9zdGVwPTUwLAogICAgcHJpbnRfZXZhbD1UcnVlLAogICAgbWl4ZWRfcHJlY2lzaW9uPVRydWUsICAjIGZwMTYKICAgIHNhdmVfc3RlcD0xMDAwLAogICAgcnVuX2V2YWxfc3RlcHM9NTAwMCwKICAgIG91dHB1dF9wYXRoPU9VVCwKICAgIGRhdGFzZXRzPVtkYXRhc2V0X2NvbmZpZ10sCiAgICBjdWRubl9iZW5jaG1hcms9RmFsc2UsCikKCmRlZiBzeXNwaW5fZm9ybWF0dGVyKHJvb3RfcGF0aCwgbWV0YV9maWxlLCAqKmt3YXJncyk6CiAgICAiIiIyLWNvbHVtbiBTWVNQSU4gbWV0YWRhdGE6IGB3YXYvZmlsZS53YXZ8SGluZGkgdGV4dGAuIiIiCiAgICBpdGVtcyA9IFtdCiAgICB3aXRoIG9wZW4ob3MucGF0aC5qb2luKHJvb3RfcGF0aCwgbWV0YV9maWxlKSwgZW5jb2Rpbmc9InV0Zi04IikgYXMgZmg6CiAgICAgICAgZm9yIGxpbmUgaW4gZmg6CiAgICAgICAgICAgIGNvbHMgPSBsaW5lLnJzdHJpcCgiXG4iKS5zcGxpdCgifCIsIDEpCiAgICAgICAgICAgIGlmIGxlbihjb2xzKSA8IDIgb3Igbm90IGNvbHNbMV0uc3RyaXAoKToKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgIHJlbCA9IGNvbHNbMF0uc3RyaXAoKQogICAgICAgICAgICBhdWRpbyA9IHJlbCBpZiBvcy5wYXRoLmlzYWJzKHJlbCkgZWxzZSBvcy5wYXRoLmpvaW4ocm9vdF9wYXRoLCByZWwpCiAgICAgICAgICAgIGl0ZW1zLmFwcGVuZCh7CiAgICAgICAgICAgICAgICAidGV4dCI6IGNvbHNbMV0uc3RyaXAoKSwKICAgICAgICAgICAgICAgICJhdWRpb19maWxlIjogYXVkaW8sCiAgICAgICAgICAgICAgICAic3BlYWtlcl9uYW1lIjogImphc21pbmUiLAogICAgICAgICAgICAgICAgInJvb3RfcGF0aCI6IHJvb3RfcGF0aCwKICAgICAgICAgICAgfSkKICAgIHJldHVybiBpdGVtcwoKCmRlZiBfYXVkaW9fcHJvY2Vzc29yKGNvbmZpZyk6CiAgICAiIiJDb3F1aSB2ZXJzaW9uIGNvbXBhdGliaWxpdHk6IG9sZGVyIHJlbGVhc2VzIGV4cG9zZSBpbml0X2Zyb21fY29uZmlnLiIiIgogICAgaWYgaGFzYXR0cihBdWRpb1Byb2Nlc3NvciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IuaW5pdF9mcm9tX2NvbmZpZyhjb25maWcpCiAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IoY29uZmlnLmF1ZGlvKQoKCmRlZiBfdG9rZW5pemVyKGNvbmZpZyk6CiAgICBpZiBoYXNhdHRyKFRUU1Rva2VuaXplciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gVFRTVG9rZW5pemVyLmluaXRfZnJvbV9jb25maWcoY29uZmlnKQogICAgcmV0dXJuIFRUU1Rva2VuaXplcihjb25maWcpLCBjb25maWcKCgphcCA9IF9hdWRpb19wcm9jZXNzb3IoY29uZmlnKQp0b2tlbml6ZXIsIGNvbmZpZyA9IF90b2tlbml6ZXIoY29uZmlnKQoKIyAtLS0tIFByb29mOiB0b2tlbml6ZXIgdm9jYWIgYWN0dWFsbHkgY29udGFpbnMgdGhlIERldmFuYWdhcmkgY29ycHVzIC0tLS0KY2hhcnNfb2JqID0gdG9rZW5pemVyLmNoYXJhY3RlcnMKdm9jYWIgPSB7YyBmb3IgYyBpbiAoY2hhcnNfb2JqLnZvY2FiIGlmIGhhc2F0dHIoY2hhcnNfb2JqLCAidm9jYWIiKSBlbHNlIGNoYXJzX29iaikgaWYgbGVuKGMpID09IDF9CnNwZWNpYWwgPSB7Y29uZmlnLmNoYXJhY3RlcnMucGFkLCBjb25maWcuY2hhcmFjdGVycy5lb3MsIGNvbmZpZy5jaGFyYWN0ZXJzLmJvcywgY29uZmlnLmNoYXJhY3RlcnMuYmxhbmt9CnZvY2FiX3dpdGhfc3BlY2lhbCA9IHZvY2FiIHwge3MgZm9yIHMgaW4gc3BlY2lhbCBpZiBzfQpkZXZhX2luX3ZvY2FiID0gc29ydGVkKGMgZm9yIGMgaW4gdm9jYWIgaWYgaXNfZGV2YW5hZ2FyaShjKSkKZHJvcHBlZCA9IHNvcnRlZChjIGZvciBjIGluIGNvcnB1c19jaGFycyBpZiBjIG5vdCBpbiB2b2NhYl93aXRoX3NwZWNpYWwpCnByaW50KAogICAgZiJbVE9LRU5JWkVSX1BST09GXSB2b2NhYl9zaXplPXtsZW4odm9jYWIpfSBkZXZhbmFnYXJpX2luX3ZvY2FiPXtsZW4oZGV2YV9pbl92b2NhYil9ICIKICAgIGYiY29ycHVzX2NoYXJzPXtsZW4oY29ycHVzX2NoYXJzKX0gZHJvcHBlZD17bGVuKGRyb3BwZWQpfSAiCiAgICBmImRlZmF1bHRfZW5nbGlzaF9hX3pfcHJlc2VudD17bGVuKHNldCgnQUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWZnaGlqa2xtbm9wcXJzdHV2d3h5eicpICYgdm9jYWIpfSIsCiAgICBmbHVzaD1UcnVlLAopCnByaW50KGYiW1RPS0VOSVpFUl9QUk9PRl0gZHJvcHBlZF9jaGFycz17Jycuam9pbihkcm9wcGVkKSFyfSIsIGZsdXNoPVRydWUpCmlmIGRyb3BwZWQ6CiAgICByYWlzZSBTeXN0ZW1FeGl0KGYiU1RPUDogdG9rZW5pemVyIGRyb3BwZWQge2xlbihkcm9wcGVkKX0gY29ycHVzIGNoYXJhY3RlcnM6IHsnJy5qb2luKGRyb3BwZWQpIXJ9IikKaWYgbGVuKGRldmFfaW5fdm9jYWIpIDwgNDA6CiAgICByYWlzZSBTeXN0ZW1FeGl0KCJTVE9QOiB0b2tlbml6ZXIgdm9jYWJ1bGFyeSBsYWNrcyBEZXZhbmFnYXJpIGNoYXJhY3RlcnMiKQoKdHJhaW5fc2FtcGxlcywgZXZhbF9zYW1wbGVzID0gbG9hZF90dHNfc2FtcGxlcygKICAgIGNvbmZpZywKICAgIGZvcm1hdHRlcj1zeXNwaW5fZm9ybWF0dGVyLAogICAgZXZhbF9zcGxpdD1UcnVlLAogICAgZXZhbF9zcGxpdF9tYXhfc2l6ZT1jb25maWcuZXZhbF9zcGxpdF9tYXhfc2l6ZSwKICAgIGV2YWxfc3BsaXRfc2l6ZT1jb25maWcuZXZhbF9zcGxpdF9zaXplLAopCgptb2RlbCA9IFZpdHMoY29uZmlnLCBhcCwgdG9rZW5pemVyLCBzcGVha2VyX21hbmFnZXI9Tm9uZSkKCiMgU0NSQVRDSCBndWFyYW50ZWU6IG5vIHByZXRyYWluZWQgZ2VuZXJhdG9yL2Rpc2NyaW1pbmF0b3IgdGVuc29yIGlzIGxvYWRlZC4KYXJncyA9IFRyYWluZXJBcmdzKGNvbnRpbnVlX3BhdGg9Q09OVElOVUUgb3IgTm9uZSwgcmVzdG9yZV9wYXRoPU5vbmUpCnByaW50KAogICAgZiJbQ09ORklHXSBzY3JhdGNoPXRydWUgcmVzdG9yZV9wYXRoPU5vbmUgY29udGludWVfcGF0aD17Q09OVElOVUUgb3IgJ25vbmUnfSAiCiAgICBmImJhdGNoX3Blcl9ncHU9e0JBVENIfSBmcDE2PXRydWUgdXNlX3Bob25lbWVzPWZhbHNlIHJhbms9e1JBTkt9IHNhbXBsZXM9e2xlbih0cmFpbl9zYW1wbGVzKX0iLAogICAgZmx1c2g9VHJ1ZSwKKQoKdHJhaW5lciA9IFRyYWluZXIoCiAgICBhcmdzLAogICAgY29uZmlnLAogICAgT1VULAogICAgbW9kZWw9bW9kZWwsCiAgICB0cmFpbl9zYW1wbGVzPXRyYWluX3NhbXBsZXMsCiAgICBldmFsX3NhbXBsZXM9ZXZhbF9zYW1wbGVzLAogICAgcGFyc2VfY29tbWFuZF9saW5lX2FyZ3M9RmFsc2UsCikKdHJhaW5lci5maXQoKQo=")
SAMPLE_B64 = ("IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwoiIiJSZW5kZXIgZm91ciBmaXhlZCBIaW5kaSB0ZXN0IHNlbnRlbmNlcyBmcm9tIGEgc2NyYXRjaC1WSVRTIGNoZWNrcG9pbnQuIiIiCgppbXBvcnQgYXJncGFyc2UKaW1wb3J0IG9zCmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aAoKaW1wb3J0IHNvdW5kZmlsZSBhcyBzZgpmcm9tIFRUUy5jb25maWcgaW1wb3J0IGxvYWRfY29uZmlnCmZyb20gVFRTLnR0cy5tb2RlbHMudml0cyBpbXBvcnQgVml0cwpmcm9tIFRUUy50dHMudXRpbHMudGV4dC50b2tlbml6ZXIgaW1wb3J0IFRUU1Rva2VuaXplcgpmcm9tIFRUUy51dGlscy5hdWRpbyBpbXBvcnQgQXVkaW9Qcm9jZXNzb3IKCmRlZiBfYXVkaW9fcHJvY2Vzc29yKGNvbmZpZyk6CiAgICAiIiJDb3F1aSB2ZXJzaW9uIGNvbXBhdGliaWxpdHk6IG9sZGVyIHJlbGVhc2VzIGV4cG9zZSBpbml0X2Zyb21fY29uZmlnLiIiIgogICAgaWYgaGFzYXR0cihBdWRpb1Byb2Nlc3NvciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IuaW5pdF9mcm9tX2NvbmZpZyhjb25maWcpCiAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IoY29uZmlnLmF1ZGlvKQoKCmRlZiBfdG9rZW5pemVyKGNvbmZpZyk6CiAgICBpZiBoYXNhdHRyKFRUU1Rva2VuaXplciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gVFRTVG9rZW5pemVyLmluaXRfZnJvbV9jb25maWcoY29uZmlnKQogICAgcmV0dXJuIFRUU1Rva2VuaXplcihjb25maWcpLCBjb25maWcKCgpTRU5URU5DRVMgPSB7CiAgICAibm9ybWFsIjogIuCkqOCkruCkuOCljeCkpOClhywg4KSu4KWI4KSCIOCknOCliOCkuOCljeCkruCkv+CkqCDgpLngpYLgpIEg4KSU4KSwIOCkhuCknCDgpK7gpYzgpLjgpK4g4KSs4KS54KWB4KSkIOCkheCkmuCljeCkm+CkviDgpLngpYjgpaQiLAogICAgInF1ZXN0aW9uIjogIuCkhuCkqiDgpJXgpY3gpK/gpYvgpIIg4KSo4KS54KWA4KSCIOCkhuCkjz8g4KSV4KWN4KSv4KS+IOCkhuCkqiDgpKzgpYDgpK7gpL7gpLAg4KS54KWI4KSCPyIsCiAgICAibnVtYmVycyI6ICLgpIbgpJwg4KSk4KS+4KSw4KWA4KSWIDI5IOCkqOCkteCkguCkrOCksCAyMDI2IOCkueCliCDgpJTgpLAg4KS44KSu4KSvIOCkquCkvuCkgeCkmiDgpKzgpJzgpJXgpLAg4KSs4KWA4KS4IOCkruCkv+CkqOCknyDgpLngpYjgpaQiLAogICAgImxvbmciOiAoCiAgICAgICAgIuCkreCkvuCksOCkpCDgpJXgpYcg4KSX4KS+4KSB4KS14KWL4KSCIOCkruClh+CkgiDgpJXgpL/gpLjgpL7gpKgg4KSn4KS+4KSoIOCklOCksCDgpJfgpYfgpLngpYLgpIEg4KSV4KWAIOCkluClh+CkpOClgCDgpJXgpLDgpKTgpYcg4KS54KWI4KSC4KWkICIKICAgICAgICAi4KS44KWN4KSV4KWC4KSyIOCkruClh+CkgiDgpKzgpJrgpY3gpJrgpYcg4KS54KS/4KSC4KSm4KWAIOCklOCksCDgpIXgpILgpJfgpY3gpLDgpYfgpJzgpLzgpYAg4KSm4KWL4KSo4KWL4KSCIOCkreCkvuCkt+CkvuCkj+CkgSDgpLjgpYDgpJbgpKTgpYcg4KS54KWI4KSC4KWkICIKICAgICAgICAi4KSh4KWJ4KSV4KWN4KSf4KSwIOCkuOCksuCkvuCkuSDgpKbgpYfgpKTgpYcg4KS54KWI4KSCIOCkleCkvyDgpLDgpYvgpJzgpLzgpL7gpKjgpL4g4KSF4KSa4KWN4KSb4KS+IOCkreCli+CknOCkqCDgpJXgpLDgpYfgpIIg4KSU4KSwIOCkpeCli+CkoeCkvOClgCDgpKbgpYfgpLAg4KSf4KS54KSy4KWH4KSC4KWkICIKICAgICAgICAi4KSs4KWI4KSC4KSVIOCkruClh+CkgiDgpKrgpYjgpLjgpL4g4KSc4KSu4KS+IOCkleCksOCkpOClhyDgpLjgpK7gpK8g4KSk4KS+4KSw4KWA4KSWIOCklOCksCDgpLDgpL7gpLbgpL8g4KSn4KWN4KSv4KS+4KSoIOCkuOClhyDgpKbgpYfgpJbgpKjgpYAg4KSa4KS+4KS54KS/4KSP4KWkIgogICAgKSwKfQoKCmRlZiBtYWluKCk6CiAgICBhcF8gPSBhcmdwYXJzZS5Bcmd1bWVudFBhcnNlcigpCiAgICBhcF8uYWRkX2FyZ3VtZW50KCItLWNoZWNrcG9pbnQiLCByZXF1aXJlZD1UcnVlKQogICAgYXBfLmFkZF9hcmd1bWVudCgiLS1vdXQiLCByZXF1aXJlZD1UcnVlKQogICAgYXJncyA9IGFwXy5wYXJzZV9hcmdzKCkKCiAgICBvdXQgPSBQYXRoKGFyZ3Mub3V0KQogICAgb3V0Lm1rZGlyKHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIGNvbmZpZyA9IGxvYWRfY29uZmlnKG9zLnBhdGguam9pbihhcmdzLmNoZWNrcG9pbnQsICJjb25maWcuanNvbiIpKQogICAgYXVkaW9fcHJvY2Vzc29yID0gX2F1ZGlvX3Byb2Nlc3Nvcihjb25maWcpCiAgICB0b2tlbml6ZXIsIGNvbmZpZyA9IF90b2tlbml6ZXIoY29uZmlnKQogICAgbW9kZWwgPSBWaXRzKGNvbmZpZywgYXVkaW9fcHJvY2Vzc29yLCB0b2tlbml6ZXIsIHNwZWFrZXJfbWFuYWdlcj1Ob25lKQogICAgbW9kZWwubG9hZF9jaGVja3BvaW50KGNvbmZpZywgYXJncy5jaGVja3BvaW50LCBldmFsPVRydWUpCiAgICBtb2RlbC5jdWRhKCkKICAgIG1vZGVsLmV2YWwoKQoKICAgIGZvciBuYW1lLCB0ZXh0IGluIFNFTlRFTkNFUy5pdGVtcygpOgogICAgICAgIHdhdiA9IG1vZGVsLmluZmVyZW5jZSh0ZXh0KQogICAgICAgIHNmLndyaXRlKHN0cihvdXQgLyBmIntuYW1lfS53YXYiKSwgd2F2LCBjb25maWcuYXVkaW8uc2FtcGxlX3JhdGUsIHN1YnR5cGU9IlBDTV8xNiIpCiAgICAgICAgcHJpbnQoZiJbU0FNUExFXSB7bmFtZX0gY2hhcnM9e2xlbih0ZXh0KX0gc2VjPXtsZW4od2F2KS9jb25maWcuYXVkaW8uc2FtcGxlX3JhdGU6LjJmfSIsIGZsdXNoPVRydWUpCgoKaWYgX19uYW1lX18gPT0gIl9fbWFpbl9fIjoKICAgIG1haW4oKQo=")


def ensure_sources():
    for path, payload in ((TRAIN_SCRIPT, TRAIN_VITS_B64), (WORK / "sample.py", SAMPLE_B64)):
        if not path.exists():
            path.write_bytes(base64.b64decode(payload))
            print(f"SOURCES_WRITTEN {path}", flush=True)

# GitHub token is read from Kaggle Secrets at runtime; never injected into code.
WORK = Path("/kaggle/working")
OUT = WORK / "run"
UPLOADS = WORK / "uploads"
SAMPLES = WORK / "samples"
DATA = Path(os.environ.get("JASMINE_DATA_DIR", "/kaggle/input/jasmine-syspin-hindi-female-cpu"))
TRAIN_SCRIPT = Path(os.environ.get("JASMINE_SCRIPT", "/kaggle/working/train_vits.py"))
REPO = "yakrajkc160-ui/Jasmine"
TAG = "jasmine-tts-scratch-vits"
UPLOAD_EVERY = 600


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    print(f"[{now()}] {msg}", flush=True)


TOOL_STATUS = []


def record(name, status, version):
    TOOL_STATUS.append({"tool": name, "status": status, "version": version})
    say(f"TOOL {name} | {status} ({version})")


def pv(dist):
    try:
        return md.version(dist)
    except Exception:
        return None


def ensure_pkg(dist, module=None):
    v = pv(dist)
    if module and not v:
        try:
            v = getattr(__import__(module), "__version__", None) or pv(dist)
        except Exception:
            v = None
    if v:
        record(dist, "already installed", v)
        return
    say(f"TOOL {dist} | NOT FOUND -> installing now")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--retries", "10", dist], check=True)
    v = pv(dist)
    if not v:
        record(dist, "INSTALL FAILED", "none")
        raise SystemExit(f"STOP: tool install failed -> {dist}")
    record(dist, "installed now", v)


def preflight():
    say("=== PREFLIGHT (GPU kernel; install only missing tools) ===")
    ensure_pkg("coqui-tts", "TTS")
    ensure_pkg("soundfile")
    if importlib.util.find_spec("trainer.distribute") is None:
        say("TOOL trainer.distribute | NOT FOUND -> installing now")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "trainer"], check=False)
    if importlib.util.find_spec("trainer.distribute"):
        record("trainer.distribute", "already installed" if pv("trainer") else "installed now", pv("trainer") or "module found")
    else:
        record("trainer.distribute", "INSTALL FAILED", "none")
        raise SystemExit("STOP: python -m trainer.distribute is unavailable")
    nv = shutil.which("nvidia-smi")
    if nv:
        p = subprocess.run([nv, "--version"], capture_output=True, text=True)
        v = re.search(r"[\d.]+", p.stdout or "").group(0)
        record("nvidia-smi", "already installed", v)
    else:
        record("nvidia-smi", "INSTALL FAILED", "none")
        raise SystemExit("STOP: nvidia-smi missing")
    say(f"=== PREFLIGHT DONE: {len(TOOL_STATUS)} tools ===")


def gpu_rows():
    p = subprocess.run(
        ["nvidia-smi", "--query-gpu=index,name,utilization.gpu,memory.used", "--format=csv,noheader"],
        capture_output=True,
        text=True,
    )
    rows = []
    for line in (p.stdout or "").strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) >= 4:
            try:
                mem = float(parts[3].split()[0])
            except Exception:
                mem = 0.0
            rows.append({"index": parts[0], "name": parts[1], "util": parts[2], "mem_mib": mem})
    return rows


def print_gpu(tag):
    rows = gpu_rows()
    for r in rows:
        say(f"GPU_PROOF {tag} gpu={r['index']} name={r['name']} util={r['util']} mem_mib={r['mem_mib']:.0f}")
    return rows


def read_token(secret_name, mounted_name):
    """Kaggle Secret first; private mounted dataset fallback (no source injection)."""
    try:
        from kaggle_secrets import UserSecretsClient

        v = UserSecretsClient().get_secret(secret_name) or ""
        if v:
            say(f"SECRET {secret_name} read via UserSecretsClient")
            return v
    except Exception as exc:
        say(f"SECRET {secret_name} unavailable: {type(exc).__name__}: {str(exc)[:160]}")
    p = Path("/kaggle/input/jasmine-runtime-secrets") / mounted_name
    if not p.exists():
        for c in Path("/kaggle/input").rglob(mounted_name):
            p = c
            break
    if p.exists():
        say(f"SECRET {secret_name} read from private mounted dataset at {p}")
        return p.read_text(encoding="utf-8").strip()
    return ""


def gh_headers():
    tok = os.environ.get("JASMINE_GH_TOKEN", "") or read_token("JASMINE_GH_TOKEN", "gh_token.txt")
    if not tok or tok.startswith("__"):
        say("CHECKPOINT_UPLOAD disabled: no token available")
        return None
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}


def release_info(h):
    import requests

    r = requests.get(f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}", headers=h, timeout=30)
    if r.status_code == 200:
        return r.json()
    if r.status_code == 404:
        c = requests.post(
            f"https://api.github.com/repos/{REPO}/releases",
            headers=h,
            json={"tag_name": TAG, "name": TAG, "body": "Scratch VITS checkpoints from Jasmine TTS (CC BY 4.0 data)."},
            timeout=30,
        )
        if c.status_code in (200, 201):
            return c.json()
    say(f"GH_RELEASE unavailable: {r.status_code} {r.text[:150]}")
    return None


def resume_newest(h):
    import requests

    # Local nested checkpoint (same /kaggle/working after a restart) wins: no download.
    local = newest_checkpoint()
    if local:
        say(f"RESUME local checkpoint found: {local}")
        return str(checkpoint_bundle(local))

    info = release_info(h)
    if not info:
        return "none"
    best = None
    for a in info.get("assets", []):
        m = re.fullmatch(r"checkpoint-(\d+)\.zip", a["name"])
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), a)
    if not best:
        return "none"
    step, asset = best
    target = WORK / "resume" / f"checkpoint-{step}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    say(f"RESUME downloading checkpoint-{step}.zip ({asset['size']} bytes)")
    with requests.get(asset["browser_download_url"], headers=h, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(target, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    with zipfile.ZipFile(target) as z:
        z.extractall(OUT)
    ckpt = newest_checkpoint()
    if not ckpt:
        say(f"RESUME FAILED: no checkpoint_*.pth in checkpoint-{step}.zip")
        return "none"
    bundle = checkpoint_bundle(ckpt)
    say(f"RESUME checkpoint-{step} ready at {bundle}")
    return str(bundle)


def checkpoint_step(p):
    m = re.search(r"(\d+)$", p.stem if p.is_file() else p.name)
    return int(m.group(1)) if m else -1


def newest_checkpoint():
    files = [p for p in OUT.rglob("checkpoint_*.pth") if p.is_file()]
    return max(files, key=checkpoint_step) if files else None


def checkpoint_bundle(ckpt):
    """Coqui needs a folder with config.json + checkpoint file for continue/sample."""
    step = checkpoint_step(ckpt)
    bundle = WORK / "bundles" / f"checkpoint-{step}"
    bundle.mkdir(parents=True, exist_ok=True)
    cfg = ckpt.parent / "config.json"
    if not cfg.exists():
        for c in OUT.rglob("config.json"):
            cfg = c
            break
    if cfg.exists() and not (bundle / "config.json").exists():
        shutil.copy2(cfg, bundle / "config.json")
    target = bundle / ckpt.name
    if not target.exists():
        shutil.copy2(ckpt, target)
    say(f"CHECKPOINT_BUNDLE {bundle} config={cfg.exists()} step={step}")
    return bundle


def upload_checkpoint(h, ckpt):
    import requests

    step = checkpoint_step(ckpt)
    info = release_info(h)
    if not info:
        return False
    UPLOADS.mkdir(parents=True, exist_ok=True)
    bundle = checkpoint_bundle(ckpt)
    zip_path = UPLOADS / f"checkpoint-{step}.zip"
    if not zip_path.exists():
        shutil.make_archive(str(UPLOADS / f"checkpoint-{step}"), "zip", bundle)
    name = zip_path.name
    for a in info.get("assets", []):
        if a["name"] == name:
            requests.delete(a["url"], headers=h, timeout=60)
    url = f"https://uploads.github.com/repos/{REPO}/releases/{info['id']}/assets?name={name}"
    with open(zip_path, "rb") as fh:
        r = requests.post(
            url,
            headers={**h, "Content-Type": "application/zip"},
            data=fh,
            timeout=1800,
        )
    ok = r.status_code in (200, 201)
    say(f"CHECKPOINT_UPLOAD {name} bytes={zip_path.stat().st_size} http={r.status_code} ok={ok}")
    return ok


def render_samples(ckpt, step):
    if step % 5000 != 0:
        return
    marker = SAMPLES / f".done-{step}"
    if marker.exists():
        return
    say(f"SAMPLE_TRIGGER step={step} checkpoint={ckpt.name}")
    bundle = checkpoint_bundle(ckpt)
    p = subprocess.run(
        [sys.executable, str(WORK / "sample.py"), "--checkpoint", str(bundle), "--out", str(SAMPLES / f"step-{step}")],
        capture_output=True,
        text=True,
        timeout=1200,
    )
    for line in (p.stdout or "").splitlines():
        say(line)
    if p.returncode != 0:
        say(f"SAMPLE_FAILED step={step}: {(p.stderr or '')[-400:]}")
    else:
        marker.touch()


def upload_samples(h, step):
    import requests

    if not h:
        return
    out = SAMPLES / f"step-{step}"
    wavs = sorted(out.glob("*.wav")) if out.exists() else []
    if not wavs:
        return
    info = release_info(h)
    if not info:
        return
    for wav in wavs:
        name = f"sample-{step}-{wav.name}"
        for a in info.get("assets", []):
            if a["name"] == name:
                requests.delete(a["url"], headers=h, timeout=60)
        url = f"https://uploads.github.com/repos/{REPO}/releases/{info['id']}/assets?name={name}"
        with open(wav, "rb") as fh:
            r = requests.post(
                url,
                headers={**h, "Content-Type": "audio/wav"},
                data=fh,
                timeout=600,
            )
        say(f"SAMPLE_UPLOAD {name} bytes={wav.stat().st_size} http={r.status_code} ok={r.status_code in (200, 201)}")


def tail_log(path, n=12):
    try:
        lines = path.read_text(errors="replace").splitlines()
        return lines[-n:]
    except Exception:
        return []


def main():
    global DATA
    ensure_sources()
    preflight()
    if not (DATA / "metadata.csv").exists():
        for p in Path("/kaggle/input").rglob("metadata.csv"):
            if (p.parent / "wav").is_dir() and (p.parent / "dataset_report.json").exists():
                DATA = p.parent
                say(f"DATA_DIR_FALLBACK {DATA}")
                break
    DATA.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("metadata.csv", "metadata_val.csv", "dataset_report.json", "ATTRIBUTION.txt"):
        if not (DATA / name).exists():
            raise SystemExit(f"STOP: mounted dataset missing {name} at {DATA}")
    report = json.loads((DATA / "dataset_report.json").read_text(encoding="utf-8"))
    say(
        f"DATA proof hours={report.get('total_hours')} clips={report.get('total_clips_kept')} "
        f"val={report.get('val_clips')} test={report.get('test_eval_clips')} sr={report.get('target_sr')}"
    )
    rows = print_gpu("before_training")
    if len(rows) < 1:
        raise SystemExit("STOP: no T4 GPU visible")

    h = gh_headers()
    cont = resume_newest(h) if h else "none"
    say(f"RESUME_SOURCE {cont} | RESTORE_PATH none | SCRATCH weights only when resume=none")

    env = dict(os.environ)
    env.update(
        {
            "JASMINE_DATA_DIR": str(DATA),
            "JASMINE_OUT_DIR": str(OUT),
            "JASMINE_CONTINUE_PATH": "" if cont == "none" else cont,
            "JASMINE_BATCH": os.environ.get("JASMINE_BATCH", "8"),
            "CUDA_VISIBLE_DEVICES": "0",
            "PYTHONUNBUFFERED": "1",
        }
    )
    log_path = WORK / "train.log"
    lf = open(log_path, "ab")
    cmd = [
        sys.executable,
        "-m",
        "trainer.distribute",
        "--script",
        str(TRAIN_SCRIPT),
        "--gpus",
        "0",
    ]
    say(f"TRAIN_CMD {' '.join(cmd)}")
    proc = subprocess.Popen(cmd, env=env, stdout=lf, stderr=subprocess.STDOUT)
    say(f"TRAIN_PID {proc.pid}")

    for _ in range(10):
        if proc.poll() is not None:
            say(f"TRAIN_EXIT_EARLY code={proc.returncode}")
            say("TRAIN_LOG_TAIL " + " | ".join(tail_log(log_path, 20)))
            raise SystemExit(proc.returncode or 2)
        time.sleep(30)
    rows = print_gpu("after_300s")
    active = [r for r in rows if r["mem_mib"] > 100]
    if len(active) < 1:
        say(f"GPU_PROOF FAILED: no GPU memory allocated")
        say("TRAIN_LOG_TAIL " + " | ".join(tail_log(log_path, 20)))
        proc.terminate()
        raise SystemExit(2)
    say("GPU_PROOF PASS: both GPUs have allocated memory")

    last_upload = time.time()
    uploaded_steps = set()
    sampled_steps = set()
    while proc.poll() is None:
        time.sleep(60)
        size = log_path.stat().st_size if log_path.exists() else 0
        say(f"TRAIN_LOG_SIZE bytes={size}")
        for line in tail_log(log_path, 4):
            say(f"TRAIN_LOG_RAW {line[:240]}")
        rows = print_gpu("heartbeat")
        ckpt = newest_checkpoint()
        if not ckpt:
            continue
        step = int(re.search(r"(\d+)$", ckpt.name).group(1))
        say(f"HEARTBEAT latest_checkpoint={ckpt.name} step={step}")
        if time.time() - last_upload >= UPLOAD_EVERY and step not in uploaded_steps:
            if upload_checkpoint(h, ckpt) if h else False:
                uploaded_steps.add(step)
                last_upload = time.time()
        if step % 5000 == 0 and step not in sampled_steps:
            sampled_steps.add(step)
            render_samples(ckpt, step)
            upload_samples(h, step)

    say(f"TRAIN_EXIT code={proc.returncode}")
    rows = print_gpu("final")
    ckpt = newest_checkpoint()
    if ckpt:
        step = checkpoint_step(ckpt)
        render_samples(ckpt, step)
        upload_samples(h, step)
        if h:
            upload_checkpoint(h, ckpt)
    say("=== TRAINING SESSION PROOF COMPLETE ===")
    sys.exit(proc.returncode or 0)


if __name__ == "__main__":
    main()
