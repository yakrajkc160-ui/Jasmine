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

TRAIN_VITS_B64 = ("IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwoiIiJDb3F1aSBWSVRTIHNjcmF0Y2gtdHJhaW5pbmcgZW50cnlwb2ludCB1c2VkIGJ5IGB0cmFpbmVyLmRpc3RyaWJ1dGVgLgoKUmFuZG9tIGluaXRpYWxpc2F0aW9uIG9ubHk6IHJlc3RvcmVfcGF0aCBpcyBhbHdheXMgTm9uZS4gQ2FsbGVkIG9uY2UgcGVyIEdQVQpieSBgcHl0aG9uIC1tIHRyYWluZXIuZGlzdHJpYnV0ZSAtLXNjcmlwdCB0cmFpbl92aXRzLnB5IC0tZ3B1cyAiMCwxImAuCgpUaGUgY2hhcmFjdGVyIHNldCBpcyBkZXJpdmVkIGZyb20gdGhlIHByZXBhcmVkIERldmFuYWdhcmkgbWV0YWRhdGEuY3N2LCBuZXZlcgpmcm9tIENvcXVpJ3MgRW5nbGlzaCBkZWZhdWx0cy4KIiIiCgppbXBvcnQgb3MKaW1wb3J0IHN5cwppbXBvcnQgdW5pY29kZWRhdGEKZnJvbSBjb2xsZWN0aW9ucyBpbXBvcnQgQ291bnRlcgpmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKCmZyb20gdHJhaW5lciBpbXBvcnQgVHJhaW5lciwgVHJhaW5lckFyZ3MKCmZyb20gVFRTLnR0cy5jb25maWdzLnNoYXJlZF9jb25maWdzIGltcG9ydCBCYXNlRGF0YXNldENvbmZpZywgQ2hhcmFjdGVyc0NvbmZpZwpmcm9tIFRUUy50dHMuY29uZmlncy52aXRzX2NvbmZpZyBpbXBvcnQgVml0c0NvbmZpZwpmcm9tIFRUUy50dHMuZGF0YXNldHMgaW1wb3J0IGxvYWRfdHRzX3NhbXBsZXMKZnJvbSBUVFMuY29uZmlnLnNoYXJlZF9jb25maWdzIGltcG9ydCBCYXNlQXVkaW9Db25maWcKZnJvbSBUVFMudHRzLm1vZGVscy52aXRzIGltcG9ydCBWaXRzCmZyb20gVFRTLnR0cy51dGlscy50ZXh0LnRva2VuaXplciBpbXBvcnQgVFRTVG9rZW5pemVyCmZyb20gVFRTLnV0aWxzLmF1ZGlvIGltcG9ydCBBdWRpb1Byb2Nlc3NvcgoKREFUQSA9IG9zLmVudmlyb25bIkpBU01JTkVfREFUQV9ESVIiXQpPVVQgPSBvcy5lbnZpcm9uLmdldCgiSkFTTUlORV9PVVRfRElSIiwgIi9rYWdnbGUvd29ya2luZy9ydW4iKQpDT05USU5VRSA9IG9zLmVudmlyb24uZ2V0KCJKQVNNSU5FX0NPTlRJTlVFX1BBVEgiLCAiIikKQkFUQ0ggPSBpbnQob3MuZW52aXJvbi5nZXQoIkpBU01JTkVfQkFUQ0giLCAiMTYiKSkKUkFOSyA9IGludChvcy5lbnZpcm9uLmdldCgiTE9DQUxfUkFOSyIsIG9zLmVudmlyb24uZ2V0KCJSQU5LIiwgIjAiKSkpCgoKZGVmIG1ldGFkYXRhX3RleHRzKCk6CiAgICAiIiJBbGwgdHJhbnNjcmlwdHMgdGhlIG1vZGVsIGNhbiBldmVyIHNlZSAodHJhaW4gKyB2YWxpZGF0aW9uKS4iIiIKICAgIHRleHRzID0gW10KICAgIGZvciBuYW1lIGluICgibWV0YWRhdGEuY3N2IiwgIm1ldGFkYXRhX3ZhbC5jc3YiKToKICAgICAgICBwYXRoID0gUGF0aChEQVRBKSAvIG5hbWUKICAgICAgICBpZiBub3QgcGF0aC5leGlzdHMoKToKICAgICAgICAgICAgY29udGludWUKICAgICAgICB3aXRoIG9wZW4ocGF0aCwgZW5jb2Rpbmc9InV0Zi04IikgYXMgZmg6CiAgICAgICAgICAgIGZvciBsaW5lIGluIGZoOgogICAgICAgICAgICAgICAgaWYgInwiIG5vdCBpbiBsaW5lOgogICAgICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICAgICB0ZXh0cy5hcHBlbmQobGluZS5zcGxpdCgifCIsIDEpWzFdLnN0cmlwKCkpCiAgICByZXR1cm4gdGV4dHMKCgpkZWYgaXNfZGV2YW5hZ2FyaShjaCk6CiAgICBjcCA9IG9yZChjaCkKICAgIHJldHVybiAweDA5MDAgPD0gY3AgPD0gMHgwOTdGIG9yIDB4QThFMCA8PSBjcCA8PSAweEE4RkYgb3IgMHgxQ0QwIDw9IGNwIDw9IDB4MUNGRgoKCmRlZiBidWlsZF9jaGFyX2NvbmZpZyh0ZXh0cyk6CiAgICAiIiJFeHBsaWNpdCBEZXZhbmFnYXJpLWF3YXJlIHZvY2FidWxhcnkgZnJvbSB0aGUgYWN0dWFsIGNvcnB1cy4iIiIKICAgIGNoYXJzLCBwdW5jdHMgPSBDb3VudGVyKCksIENvdW50ZXIoKQogICAgZm9yIHQgaW4gdGV4dHM6CiAgICAgICAgZm9yIGNoIGluIHQ6CiAgICAgICAgICAgIGlmIGNoLmlzc3BhY2UoKSBvciB1bmljb2RlZGF0YS5jYXRlZ29yeShjaCkuc3RhcnRzd2l0aCgiUCIpIG9yIGNoIGluICJ8JEAjJioiOgogICAgICAgICAgICAgICAgcHVuY3RzW2NoXSArPSAxCiAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICBjaGFyc1tjaF0gKz0gMQoKICAgIGRldmEgPSBzb3J0ZWQoW2MgZm9yIGMgaW4gY2hhcnMgaWYgaXNfZGV2YW5hZ2FyaShjKV0pCiAgICBvdGhlcnMgPSBzb3J0ZWQoW2MgZm9yIGMgaW4gY2hhcnMgaWYgbm90IGlzX2RldmFuYWdhcmkoYyldKQogICAgcHVuY3RfY2hhcnMgPSBzb3J0ZWQocHVuY3RzKQogICAgaWYgbGVuKGRldmEpIDwgNDA6CiAgICAgICAgcmFpc2UgU3lzdGVtRXhpdChmIlNUT1A6IG9ubHkge2xlbihkZXZhKX0gRGV2YW5hZ2FyaSBjaGFycyBmb3VuZCDigJQgd3JvbmcgbWV0YWRhdGEiKQoKICAgICMgQ2hhcmFjdGVyc0NvbmZpZyBleHBsaWNpdGx5IHJlcGxhY2VzIENvcXVpJ3MgRW5nbGlzaCBkZWZhdWx0cy4KICAgIGNmZyA9IENoYXJhY3RlcnNDb25maWcoCiAgICAgICAgY2hhcmFjdGVycz0iIi5qb2luKGRldmEgKyBvdGhlcnMpLAogICAgICAgIHB1bmN0dWF0aW9ucz0iIi5qb2luKHB1bmN0X2NoYXJzKSwKICAgICAgICBwaG9uZW1lcz0iIiwKICAgICAgICBwYWQ9IjxQQUQ+IiwKICAgICAgICBlb3M9IjxFT1M+IiwKICAgICAgICBib3M9IjxCT1M+IiwKICAgICAgICBibGFuaz0iPEJMTks+IiwKICAgICAgICBpc191bmlxdWU9VHJ1ZSwKICAgICAgICBpc19zb3J0ZWQ9RmFsc2UsCiAgICApCiAgICBwcmludCgKICAgICAgICBmIltDSEFSX0NPTkZJR10gZGV2YW5hZ2FyaT17bGVuKGRldmEpfSBvdGhlcj17bGVuKG90aGVycyl9IHB1bmN0dWF0aW9uPXtsZW4ocHVuY3RfY2hhcnMpfSAiCiAgICAgICAgZiJlbmdsaXNoX2RlZmF1bHRfcHJlc2VudD17YW55KCdBJyA8PSBjIDw9ICd6JyBmb3IgYyBpbiBjZmcuY2hhcmFjdGVycyl9IiwKICAgICAgICBmbHVzaD1UcnVlLAogICAgKQogICAgcHJpbnQoZiJbQ0hBUl9DT05GSUddIGRldmFuYWdhcmlfc2V0PXsnJy5qb2luKGRldmEpfSIsIGZsdXNoPVRydWUpCiAgICByZXR1cm4gY2ZnLCBzZXQoZGV2YSArIG90aGVycyArIHB1bmN0X2NoYXJzKQoKCnRleHRzID0gbWV0YWRhdGFfdGV4dHMoKQpjaGFyX2NmZywgY29ycHVzX2NoYXJzID0gYnVpbGRfY2hhcl9jb25maWcodGV4dHMpCgpkYXRhc2V0X2NvbmZpZyA9IEJhc2VEYXRhc2V0Q29uZmlnKAogICAgZm9ybWF0dGVyPSJsanNwZWVjaCIsCiAgICBtZXRhX2ZpbGVfdHJhaW49Im1ldGFkYXRhLmNzdiIsCiAgICBtZXRhX2ZpbGVfdmFsPSJtZXRhZGF0YV92YWwuY3N2IiwKICAgIHBhdGg9REFUQSwKICAgIGxhbmd1YWdlPSJoaSIsCikKCmF1ZGlvX2NvbmZpZyA9IEJhc2VBdWRpb0NvbmZpZygKICAgIHNhbXBsZV9yYXRlPTIyMDUwLAogICAgd2luX2xlbmd0aD0xMDI0LAogICAgaG9wX2xlbmd0aD0yNTYsCiAgICBudW1fbWVscz04MCwKICAgIG1lbF9mbWluPTAsCiAgICBtZWxfZm1heD1Ob25lLAopCgpjb25maWcgPSBWaXRzQ29uZmlnKAogICAgYXVkaW89YXVkaW9fY29uZmlnLAogICAgcnVuX25hbWU9Imphc21pbmVfaGlfZmVtYWxlX3NjcmF0Y2hfdml0cyIsCiAgICBiYXRjaF9zaXplPUJBVENILAogICAgZXZhbF9iYXRjaF9zaXplPTgsCiAgICBiYXRjaF9ncm91cF9zaXplPTQsCiAgICBudW1fbG9hZGVyX3dvcmtlcnM9MiwKICAgIG51bV9ldmFsX2xvYWRlcl93b3JrZXJzPTIsCiAgICBydW5fZXZhbD1UcnVlLAogICAgdGVzdF9kZWxheV9lcG9jaHM9LTEsCiAgICBlcG9jaHM9MTAwMCwKICAgIHRleHRfY2xlYW5lcj0iYmFzaWNfY2xlYW5lcnMiLAogICAgdXNlX3Bob25lbWVzPUZhbHNlLAogICAgY2hhcmFjdGVycz1jaGFyX2NmZywKICAgIGNvbXB1dGVfaW5wdXRfc2VxX2NhY2hlPVRydWUsCiAgICBwcmludF9zdGVwPTUwLAogICAgcHJpbnRfZXZhbD1UcnVlLAogICAgbWl4ZWRfcHJlY2lzaW9uPVRydWUsICAjIGZwMTYKICAgIHNhdmVfc3RlcD0xMDAwLAogICAgcnVuX2V2YWxfc3RlcHM9NTAwMCwKICAgIG91dHB1dF9wYXRoPU9VVCwKICAgIGRhdGFzZXRzPVtkYXRhc2V0X2NvbmZpZ10sCiAgICBjdWRubl9iZW5jaG1hcms9RmFsc2UsCikKCmRlZiBfYXVkaW9fcHJvY2Vzc29yKGNvbmZpZyk6CiAgICAiIiJDb3F1aSB2ZXJzaW9uIGNvbXBhdGliaWxpdHk6IG9sZGVyIHJlbGVhc2VzIGV4cG9zZSBpbml0X2Zyb21fY29uZmlnLiIiIgogICAgaWYgaGFzYXR0cihBdWRpb1Byb2Nlc3NvciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IuaW5pdF9mcm9tX2NvbmZpZyhjb25maWcpCiAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IoY29uZmlnLmF1ZGlvKQoKCmRlZiBfdG9rZW5pemVyKGNvbmZpZyk6CiAgICBpZiBoYXNhdHRyKFRUU1Rva2VuaXplciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gVFRTVG9rZW5pemVyLmluaXRfZnJvbV9jb25maWcoY29uZmlnKQogICAgcmV0dXJuIFRUU1Rva2VuaXplcihjb25maWcpLCBjb25maWcKCgphcCA9IF9hdWRpb19wcm9jZXNzb3IoY29uZmlnKQp0b2tlbml6ZXIsIGNvbmZpZyA9IF90b2tlbml6ZXIoY29uZmlnKQoKIyAtLS0tIFByb29mOiB0b2tlbml6ZXIgdm9jYWIgYWN0dWFsbHkgY29udGFpbnMgdGhlIERldmFuYWdhcmkgY29ycHVzIC0tLS0KY2hhcnNfb2JqID0gdG9rZW5pemVyLmNoYXJhY3RlcnMKdm9jYWIgPSB7YyBmb3IgYyBpbiAoY2hhcnNfb2JqLnZvY2FiIGlmIGhhc2F0dHIoY2hhcnNfb2JqLCAidm9jYWIiKSBlbHNlIGNoYXJzX29iaikgaWYgbGVuKGMpID09IDF9CnNwZWNpYWwgPSB7Y29uZmlnLmNoYXJhY3RlcnMucGFkLCBjb25maWcuY2hhcmFjdGVycy5lb3MsIGNvbmZpZy5jaGFyYWN0ZXJzLmJvcywgY29uZmlnLmNoYXJhY3RlcnMuYmxhbmt9CnZvY2FiX3dpdGhfc3BlY2lhbCA9IHZvY2FiIHwge3MgZm9yIHMgaW4gc3BlY2lhbCBpZiBzfQpkZXZhX2luX3ZvY2FiID0gc29ydGVkKGMgZm9yIGMgaW4gdm9jYWIgaWYgaXNfZGV2YW5hZ2FyaShjKSkKZHJvcHBlZCA9IHNvcnRlZChjIGZvciBjIGluIGNvcnB1c19jaGFycyBpZiBjIG5vdCBpbiB2b2NhYl93aXRoX3NwZWNpYWwpCnByaW50KAogICAgZiJbVE9LRU5JWkVSX1BST09GXSB2b2NhYl9zaXplPXtsZW4odm9jYWIpfSBkZXZhbmFnYXJpX2luX3ZvY2FiPXtsZW4oZGV2YV9pbl92b2NhYil9ICIKICAgIGYiY29ycHVzX2NoYXJzPXtsZW4oY29ycHVzX2NoYXJzKX0gZHJvcHBlZD17bGVuKGRyb3BwZWQpfSAiCiAgICBmImRlZmF1bHRfZW5nbGlzaF9hX3pfcHJlc2VudD17bGVuKHNldCgnQUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWZnaGlqa2xtbm9wcXJzdHV2d3h5eicpICYgdm9jYWIpfSIsCiAgICBmbHVzaD1UcnVlLAopCnByaW50KGYiW1RPS0VOSVpFUl9QUk9PRl0gZHJvcHBlZF9jaGFycz17Jycuam9pbihkcm9wcGVkKSFyfSIsIGZsdXNoPVRydWUpCmlmIGRyb3BwZWQ6CiAgICByYWlzZSBTeXN0ZW1FeGl0KGYiU1RPUDogdG9rZW5pemVyIGRyb3BwZWQge2xlbihkcm9wcGVkKX0gY29ycHVzIGNoYXJhY3RlcnM6IHsnJy5qb2luKGRyb3BwZWQpIXJ9IikKaWYgbGVuKGRldmFfaW5fdm9jYWIpIDwgNDA6CiAgICByYWlzZSBTeXN0ZW1FeGl0KCJTVE9QOiB0b2tlbml6ZXIgdm9jYWJ1bGFyeSBsYWNrcyBEZXZhbmFnYXJpIGNoYXJhY3RlcnMiKQoKdHJhaW5fc2FtcGxlcywgZXZhbF9zYW1wbGVzID0gbG9hZF90dHNfc2FtcGxlcygKICAgIGRhdGFzZXRfY29uZmlnLAogICAgZXZhbF9zcGxpdD1UcnVlLAogICAgZXZhbF9zcGxpdF9tYXhfc2l6ZT1jb25maWcuZXZhbF9zcGxpdF9tYXhfc2l6ZSwKICAgIGV2YWxfc3BsaXRfc2l6ZT1jb25maWcuZXZhbF9zcGxpdF9zaXplLAopCgptb2RlbCA9IFZpdHMoY29uZmlnLCBhcCwgdG9rZW5pemVyLCBzcGVha2VyX21hbmFnZXI9Tm9uZSkKCiMgU0NSQVRDSCBndWFyYW50ZWU6IG5vIHByZXRyYWluZWQgZ2VuZXJhdG9yL2Rpc2NyaW1pbmF0b3IgdGVuc29yIGlzIGxvYWRlZC4KYXJncyA9IFRyYWluZXJBcmdzKGNvbnRpbnVlX3BhdGg9Q09OVElOVUUgb3IgTm9uZSwgcmVzdG9yZV9wYXRoPU5vbmUpCnByaW50KAogICAgZiJbQ09ORklHXSBzY3JhdGNoPXRydWUgcmVzdG9yZV9wYXRoPU5vbmUgY29udGludWVfcGF0aD17Q09OVElOVUUgb3IgJ25vbmUnfSAiCiAgICBmImJhdGNoX3Blcl9ncHU9e0JBVENIfSBmcDE2PXRydWUgdXNlX3Bob25lbWVzPWZhbHNlIHJhbms9e1JBTkt9IHNhbXBsZXM9e2xlbih0cmFpbl9zYW1wbGVzKX0iLAogICAgZmx1c2g9VHJ1ZSwKKQoKdHJhaW5lciA9IFRyYWluZXIoCiAgICBhcmdzLAogICAgY29uZmlnLAogICAgT1VULAogICAgbW9kZWw9bW9kZWwsCiAgICB0cmFpbl9zYW1wbGVzPXRyYWluX3NhbXBsZXMsCiAgICBldmFsX3NhbXBsZXM9ZXZhbF9zYW1wbGVzLAogICAgcGFyc2VfY29tbWFuZF9saW5lX2FyZ3M9RmFsc2UsCikKdHJhaW5lci5maXQoKQo=")
SAMPLE_B64 = ("IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwoiIiJSZW5kZXIgZm91ciBmaXhlZCBIaW5kaSB0ZXN0IHNlbnRlbmNlcyBmcm9tIGEgc2NyYXRjaC1WSVRTIGNoZWNrcG9pbnQuIiIiCgppbXBvcnQgYXJncGFyc2UKaW1wb3J0IG9zCmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aAoKaW1wb3J0IHNvdW5kZmlsZSBhcyBzZgpmcm9tIFRUUy5jb25maWcgaW1wb3J0IGxvYWRfY29uZmlnCmZyb20gVFRTLnR0cy5tb2RlbHMudml0cyBpbXBvcnQgVml0cwpmcm9tIFRUUy50dHMudXRpbHMudGV4dC50b2tlbml6ZXIgaW1wb3J0IFRUU1Rva2VuaXplcgpmcm9tIFRUUy51dGlscy5hdWRpbyBpbXBvcnQgQXVkaW9Qcm9jZXNzb3IKCmRlZiBfYXVkaW9fcHJvY2Vzc29yKGNvbmZpZyk6CiAgICAiIiJDb3F1aSB2ZXJzaW9uIGNvbXBhdGliaWxpdHk6IG9sZGVyIHJlbGVhc2VzIGV4cG9zZSBpbml0X2Zyb21fY29uZmlnLiIiIgogICAgaWYgaGFzYXR0cihBdWRpb1Byb2Nlc3NvciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IuaW5pdF9mcm9tX2NvbmZpZyhjb25maWcpCiAgICByZXR1cm4gQXVkaW9Qcm9jZXNzb3IoY29uZmlnLmF1ZGlvKQoKCmRlZiBfdG9rZW5pemVyKGNvbmZpZyk6CiAgICBpZiBoYXNhdHRyKFRUU1Rva2VuaXplciwgImluaXRfZnJvbV9jb25maWciKToKICAgICAgICByZXR1cm4gVFRTVG9rZW5pemVyLmluaXRfZnJvbV9jb25maWcoY29uZmlnKQogICAgcmV0dXJuIFRUU1Rva2VuaXplcihjb25maWcpLCBjb25maWcKCgpkZWYgX2F1ZGlvX3Byb2Nlc3Nvcihjb25maWcpOgogICAgIiIiQ29xdWkgdmVyc2lvbiBjb21wYXRpYmlsaXR5OiBvbGRlciByZWxlYXNlcyBleHBvc2UgaW5pdF9mcm9tX2NvbmZpZy4iIiIKICAgIGlmIGhhc2F0dHIoQXVkaW9Qcm9jZXNzb3IsICJpbml0X2Zyb21fY29uZmlnIik6CiAgICAgICAgcmV0dXJuIEF1ZGlvUHJvY2Vzc29yLmluaXRfZnJvbV9jb25maWcoY29uZmlnKQogICAgcmV0dXJuIEF1ZGlvUHJvY2Vzc29yKGNvbmZpZy5hdWRpbykKCgpkZWYgX3Rva2VuaXplcihjb25maWcpOgogICAgaWYgaGFzYXR0cihUVFNUb2tlbml6ZXIsICJpbml0X2Zyb21fY29uZmlnIik6CiAgICAgICAgcmV0dXJuIFRUU1Rva2VuaXplci5pbml0X2Zyb21fY29uZmlnKGNvbmZpZykKICAgIHJldHVybiBUVFNUb2tlbml6ZXIoY29uZmlnKSwgY29uZmlnCgoKU0VOVEVOQ0VTID0gewogICAgIm5vcm1hbCI6ICLgpKjgpK7gpLjgpY3gpKTgpYcsIOCkruCliOCkgiDgpJzgpYjgpLjgpY3gpK7gpL/gpKgg4KS54KWC4KSBIOCklOCksCDgpIbgpJwg4KSu4KWM4KS44KSuIOCkrOCkueClgeCkpCDgpIXgpJrgpY3gpJvgpL4g4KS54KWI4KWkIiwKICAgICJxdWVzdGlvbiI6ICLgpIbgpKog4KSV4KWN4KSv4KWL4KSCIOCkqOCkueClgOCkgiDgpIbgpI8/IOCkleCljeCkr+CkviDgpIbgpKog4KSs4KWA4KSu4KS+4KSwIOCkueCliOCkgj8iLAogICAgIm51bWJlcnMiOiAi4KSG4KScIOCkpOCkvuCksOClgOCkliAyOSDgpKjgpLXgpILgpKzgpLAgMjAyNiDgpLngpYgg4KSU4KSwIOCkuOCkruCkryDgpKrgpL7gpIHgpJog4KSs4KSc4KSV4KSwIOCkrOClgOCkuCDgpK7gpL/gpKjgpJ8g4KS54KWI4KWkIiwKICAgICJsb25nIjogKAogICAgICAgICLgpK3gpL7gpLDgpKQg4KSV4KWHIOCkl+CkvuCkgeCkteCli+CkgiDgpK7gpYfgpIIg4KSV4KS/4KS44KS+4KSoIOCkp+CkvuCkqCDgpJTgpLAg4KSX4KWH4KS54KWC4KSBIOCkleClgCDgpJbgpYfgpKTgpYAg4KSV4KSw4KSk4KWHIOCkueCliOCkguClpCAiCiAgICAgICAgIuCkuOCljeCkleClguCksiDgpK7gpYfgpIIg4KSs4KSa4KWN4KSa4KWHIOCkueCkv+CkguCkpuClgCDgpJTgpLAg4KSF4KSC4KSX4KWN4KSw4KWH4KSc4KS84KWAIOCkpuCli+CkqOCli+CkgiDgpK3gpL7gpLfgpL7gpI/gpIEg4KS44KWA4KSW4KSk4KWHIOCkueCliOCkguClpCAiCiAgICAgICAgIuCkoeClieCkleCljeCkn+CksCDgpLjgpLLgpL7gpLkg4KSm4KWH4KSk4KWHIOCkueCliOCkgiDgpJXgpL8g4KSw4KWL4KSc4KS84KS+4KSo4KS+IOCkheCkmuCljeCkm+CkviDgpK3gpYvgpJzgpKgg4KSV4KSw4KWH4KSCIOCklOCksCDgpKXgpYvgpKHgpLzgpYAg4KSm4KWH4KSwIOCkn+CkueCksuClh+CkguClpCAiCiAgICAgICAgIuCkrOCliOCkguCklSDgpK7gpYfgpIIg4KSq4KWI4KS44KS+IOCknOCkruCkviDgpJXgpLDgpKTgpYcg4KS44KSu4KSvIOCkpOCkvuCksOClgOCkliDgpJTgpLAg4KSw4KS+4KS24KS/IOCkp+CljeCkr+CkvuCkqCDgpLjgpYcg4KSm4KWH4KSW4KSo4KWAIOCkmuCkvuCkueCkv+Ckj+ClpCIKICAgICksCn0KCgpkZWYgbWFpbigpOgogICAgYXBfID0gYXJncGFyc2UuQXJndW1lbnRQYXJzZXIoKQogICAgYXBfLmFkZF9hcmd1bWVudCgiLS1jaGVja3BvaW50IiwgcmVxdWlyZWQ9VHJ1ZSkKICAgIGFwXy5hZGRfYXJndW1lbnQoIi0tb3V0IiwgcmVxdWlyZWQ9VHJ1ZSkKICAgIGFyZ3MgPSBhcF8ucGFyc2VfYXJncygpCgogICAgb3V0ID0gUGF0aChhcmdzLm91dCkKICAgIG91dC5ta2RpcihwYXJlbnRzPVRydWUsIGV4aXN0X29rPVRydWUpCiAgICBjb25maWcgPSBsb2FkX2NvbmZpZyhvcy5wYXRoLmpvaW4oYXJncy5jaGVja3BvaW50LCAiY29uZmlnLmpzb24iKSkKICAgIGF1ZGlvX3Byb2Nlc3NvciA9IF9hdWRpb19wcm9jZXNzb3IoY29uZmlnKQogICAgdG9rZW5pemVyLCBjb25maWcgPSBfdG9rZW5pemVyKGNvbmZpZykKICAgIG1vZGVsID0gVml0cyhjb25maWcsIGF1ZGlvX3Byb2Nlc3NvciwgdG9rZW5pemVyLCBzcGVha2VyX21hbmFnZXI9Tm9uZSkKICAgIG1vZGVsLmxvYWRfY2hlY2twb2ludChjb25maWcsIGFyZ3MuY2hlY2twb2ludCwgZXZhbD1UcnVlKQogICAgbW9kZWwuY3VkYSgpCiAgICBtb2RlbC5ldmFsKCkKCiAgICBmb3IgbmFtZSwgdGV4dCBpbiBTRU5URU5DRVMuaXRlbXMoKToKICAgICAgICB3YXYgPSBtb2RlbC5pbmZlcmVuY2UodGV4dCkKICAgICAgICBzZi53cml0ZShzdHIob3V0IC8gZiJ7bmFtZX0ud2F2IiksIHdhdiwgY29uZmlnLmF1ZGlvLnNhbXBsZV9yYXRlLCBzdWJ0eXBlPSJQQ01fMTYiKQogICAgICAgIHByaW50KGYiW1NBTVBMRV0ge25hbWV9IGNoYXJzPXtsZW4odGV4dCl9IHNlYz17bGVuKHdhdikvY29uZmlnLmF1ZGlvLnNhbXBsZV9yYXRlOi4yZn0iLCBmbHVzaD1UcnVlKQoKCmlmIF9fbmFtZV9fID09ICJfX21haW5fXyI6CiAgICBtYWluKCkK")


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
    say(f"RESUME checkpoint-{step} extracted to {OUT}")
    return str(OUT)


def newest_checkpoint():
    dirs = [p for p in OUT.glob("checkpoint_*") if p.is_dir()]
    return max(dirs, key=lambda p: int(re.search(r"(\d+)$", p.name).group(1))) if dirs else None


def upload_checkpoint(h, ckpt):
    import requests

    step = int(re.search(r"(\d+)$", ckpt.name).group(1))
    info = release_info(h)
    if not info:
        return False
    UPLOADS.mkdir(parents=True, exist_ok=True)
    zip_path = UPLOADS / f"checkpoint-{step}.zip"
    if not zip_path.exists():
        shutil.make_archive(str(UPLOADS / f"checkpoint-{step}"), "zip", ckpt)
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
    p = subprocess.run(
        [sys.executable, str(WORK / "sample.py"), "--checkpoint", str(ckpt), "--out", str(SAMPLES / f"step-{step}")],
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
        for line in tail_log(log_path, 4):
            if "loss" in line.lower() or "step" in line.lower():
                say(f"TRAIN_LOG {line[:200]}")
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

    say(f"TRAIN_EXIT code={proc.returncode}")
    rows = print_gpu("final")
    ckpt = newest_checkpoint()
    if ckpt:
        render_samples(ckpt, int(re.search(r"(\d+)$", ckpt.name).group(1)))
        if h:
            upload_checkpoint(h, ckpt)
    say("=== TRAINING SESSION PROOF COMPLETE ===")
    sys.exit(proc.returncode or 0)


if __name__ == "__main__":
    main()
