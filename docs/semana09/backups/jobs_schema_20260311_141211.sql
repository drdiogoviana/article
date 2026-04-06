--
-- PostgreSQL database dump
--

\restrict W5fhYhkuATTh6oIeDfQf3f9s19LejPo5Teg6672xVHOj304PrXcsOZVEBjx9MeY

-- Dumped from database version 17.6
-- Dumped by pg_dump version 17.9

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: jobs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.jobs (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    folder_id uuid,
    type text NOT NULL,
    payload jsonb DEFAULT '{}'::jsonb NOT NULL,
    status text DEFAULT 'queued'::text NOT NULL,
    error text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT jobs_status_check CHECK ((status = ANY (ARRAY['queued'::text, 'running'::text, 'done'::text, 'failed'::text])))
);


--
-- Name: jobs jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.jobs
    ADD CONSTRAINT jobs_pkey PRIMARY KEY (id);


--
-- Name: idx_jobs_user_folder_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_jobs_user_folder_status ON public.jobs USING btree (user_id, folder_id, status);


--
-- Name: jobs jobs_folder_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.jobs
    ADD CONSTRAINT jobs_folder_id_fkey FOREIGN KEY (folder_id) REFERENCES public.folders(id) ON DELETE CASCADE;


--
-- Name: jobs; Type: ROW SECURITY; Schema: public; Owner: -
--

ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;

--
-- Name: jobs jobs_delete_own; Type: POLICY; Schema: public; Owner: -
--

CREATE POLICY jobs_delete_own ON public.jobs FOR DELETE USING (((user_id = auth.uid()) AND ((folder_id IS NULL) OR (EXISTS ( SELECT 1
   FROM public.folders f
  WHERE ((f.id = jobs.folder_id) AND (f.user_id = auth.uid())))))));


--
-- Name: jobs jobs_insert_own; Type: POLICY; Schema: public; Owner: -
--

CREATE POLICY jobs_insert_own ON public.jobs FOR INSERT WITH CHECK (((user_id = auth.uid()) AND ((folder_id IS NULL) OR (EXISTS ( SELECT 1
   FROM public.folders f
  WHERE ((f.id = jobs.folder_id) AND (f.user_id = auth.uid())))))));


--
-- Name: jobs jobs_select_own; Type: POLICY; Schema: public; Owner: -
--

CREATE POLICY jobs_select_own ON public.jobs FOR SELECT USING (((user_id = auth.uid()) AND ((folder_id IS NULL) OR (EXISTS ( SELECT 1
   FROM public.folders f
  WHERE ((f.id = jobs.folder_id) AND (f.user_id = auth.uid())))))));


--
-- Name: jobs jobs_update_own; Type: POLICY; Schema: public; Owner: -
--

CREATE POLICY jobs_update_own ON public.jobs FOR UPDATE USING (((user_id = auth.uid()) AND ((folder_id IS NULL) OR (EXISTS ( SELECT 1
   FROM public.folders f
  WHERE ((f.id = jobs.folder_id) AND (f.user_id = auth.uid()))))))) WITH CHECK (((user_id = auth.uid()) AND ((folder_id IS NULL) OR (EXISTS ( SELECT 1
   FROM public.folders f
  WHERE ((f.id = jobs.folder_id) AND (f.user_id = auth.uid())))))));


--
-- PostgreSQL database dump complete
--

\unrestrict W5fhYhkuATTh6oIeDfQf3f9s19LejPo5Teg6672xVHOj304PrXcsOZVEBjx9MeY

