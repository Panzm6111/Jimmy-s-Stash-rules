"""Current native probe endpoints. Legacy device cron overlays are retired."""
from curated_pools import AI_TOP8

CLASH_ROUTING_VERSION = STASH_ROUTING_VERSION = 'ROUTE-20261215.2'
ENDPOINTS = {AI_TOP8: 'https://chatgpt.com/'}
# Kept as an empty compatibility export for the local snapshot composer.
MANAGED = {}
