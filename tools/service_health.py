"""Current native probe endpoints. Legacy device cron overlays are retired."""
from curated_pools import AI_TOP12, AI_REGIONS

CLASH_ROUTING_VERSION = STASH_ROUTING_VERSION = 'ROUTE-20261219.1'
ENDPOINTS = dict.fromkeys((AI_TOP12, *AI_REGIONS), 'https://chatgpt.com/')
# Kept as an empty compatibility export for the local snapshot composer.
MANAGED = {}
