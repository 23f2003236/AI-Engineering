# Hybrid Retrieval and Reranking

Production retrieval combines two complementary first-stage retrievers.

## Lexical retrieval with BM25

BM25 ranks chunks by keyword relevance. It is strong on exact identifiers such as
service names, error codes and product SKUs where embeddings often blur details.

## Dense retrieval

Dense retrieval embeds the query and every chunk into the same vector space and
ranks by cosine similarity. It captures meaning even when the question and the
document use different words.

## Reciprocal Rank Fusion

The two ranked lists are merged with Reciprocal Rank Fusion (RRF). Each document
gets the score sum of 1 / (k + rank) across the lists, where the constant k is 60.
RRF needs no score calibration and is robust across corpora.

## Reranking and diversity

A cross-encoder reranker rescores the top 20 fused candidates and keeps the best
5 for the language model. When results are too repetitive, Maximal Marginal
Relevance (MMR) is applied with lambda 0.7 to balance relevance against diversity.
