# Document Ingestion Pipeline

Uploaded documents flow through a queue-based pipeline so that slow parsing and
embedding work never blocks an API request.

## Stages

1. Upload: clients send files to the upload API. Raw files are stored in object
   storage under a content-addressed key.
2. Queue: a job is pushed to the `ingest-jobs` queue with the document id and
   content hash.
3. Workers: ingestion workers consume from the `ingest-jobs` queue, parse text,
   split it into overlapping chunks and compute embeddings.
4. Index: chunks and vectors are written to the vector store in a single
   transaction.

## Idempotency and failures

The content hash is the idempotency key. If a job is delivered twice with the same
hash, the worker skips re-embedding and acknowledges the message immediately.

Failed jobs are retried up to 3 times with exponential backoff. After 3 failed
attempts the job is moved to the dead-letter queue (DLQ) and an alert is sent to
the on-call engineer. Replaying a DLQ message is safe because ingestion is
idempotent.
