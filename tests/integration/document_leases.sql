-- Run only in the disposable database. Keep the synthetic claim invisible to the live worker.
BEGIN;
DO $$
DECLARE
    member uuid;
    first_claim record;
    replacement record;
    last_claim record;
BEGIN
    SELECT id INTO STRICT member FROM public.users WHERE email_key='race@example.com';
    INSERT INTO public.documents(owner_id,key_hash,sha256,format,content)
    VALUES(member,'synthetic','digest','pdf','%PDF-fixture');
    SELECT * INTO STRICT first_claim FROM public.claim_document();
    ASSERT first_claim.owner_id=member;
    ASSERT NOT EXISTS(SELECT FROM public.claim_document());
    UPDATE public.documents SET available_at=now()-interval '1 second' WHERE id=first_claim.id;
    SELECT * INTO STRICT replacement FROM public.claim_document();
    ASSERT first_claim.lease<>replacement.lease;
    ASSERT NOT public.finish_document(first_claim.id,member,first_claim.lease,'invalid_document',null);
    ASSERT NOT public.finish_document(replacement.id,gen_random_uuid(),replacement.lease,'invalid_document',null);
    ASSERT public.finish_document(replacement.id,member,replacement.lease,'parser_unavailable',null);
    ASSERT EXISTS(SELECT FROM public.documents WHERE id=first_claim.id AND state='queued'
                  AND available_at>now() AND content IS NOT NULL);
    UPDATE public.documents SET available_at=now() WHERE id=first_claim.id;
    SELECT * INTO STRICT last_claim FROM public.claim_document();
    ASSERT public.finish_document(last_claim.id,member,last_claim.lease,'parser_unavailable',null);
    ASSERT EXISTS(SELECT FROM public.documents WHERE id=first_claim.id AND state='failed'
                  AND attempts=3 AND content IS NULL AND lease IS NULL);
    INSERT INTO public.documents(owner_id,key_hash,sha256,format,content)
    VALUES(member,'delete','digest','pdf','%PDF-fixture');
    SELECT * INTO STRICT last_claim FROM public.claim_document();
    DELETE FROM public.documents WHERE id=last_claim.id;
    ASSERT NOT public.finish_document(last_claim.id,member,last_claim.lease,null,'{}');
END $$;
ROLLBACK;
