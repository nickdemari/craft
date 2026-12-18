# One row per open PR that isn't a draft: when it became ready for review.
.data.search.nodes[] | select(.number != null) | ((.timelineItems.nodes[0].createdAt // .createdAt) | fromdateiso8601)
