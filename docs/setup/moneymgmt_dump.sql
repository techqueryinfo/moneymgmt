--
-- PostgreSQL database dump
--

\restrict KnQj3Ve73tj5GSF2KpLlW9a2y9sCusV5Tll9nIZ5POd4WFIAEsh0ctUt5YFuWZg

-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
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
-- Name: account_balance_snapshots; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.account_balance_snapshots (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid NOT NULL,
    balance numeric(18,2) NOT NULL,
    effective_date date NOT NULL,
    source character varying(16) NOT NULL,
    note text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    ref_type character varying(16),
    ref_id uuid
);


--
-- Name: accounts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.accounts (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    owner_member_id uuid,
    name character varying(255) NOT NULL,
    institution character varying(255),
    account_type character varying(24) NOT NULL,
    currency character varying(8) NOT NULL,
    opening_balance numeric(18,2) NOT NULL,
    current_balance numeric(18,2) NOT NULL,
    masked_identifier character varying(64),
    is_shared boolean NOT NULL,
    status character varying(16) NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_logs (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    actor_user_id uuid,
    entity_type character varying(32) NOT NULL,
    entity_id uuid NOT NULL,
    action character varying(16) NOT NULL,
    changes jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: budget_categories; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.budget_categories (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    budget_id uuid NOT NULL,
    category_id uuid NOT NULL,
    limit_amount numeric(18,2) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: budgets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.budgets (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    name character varying(255) NOT NULL,
    period_type character varying(16) NOT NULL,
    period_start date NOT NULL,
    overall_limit numeric(18,2),
    carry_forward boolean NOT NULL,
    alert_thresholds jsonb NOT NULL,
    status character varying(16) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: dismissed_notifications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dismissed_notifications (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    user_id uuid NOT NULL,
    alert_key character varying(128) NOT NULL,
    dismissed_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: documents; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.documents (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    uploaded_by uuid NOT NULL,
    entity_type character varying(32) NOT NULL,
    entity_id uuid,
    original_filename character varying(255) NOT NULL,
    stored_filename character varying(255) NOT NULL,
    mime_type character varying(128) NOT NULL,
    file_size integer NOT NULL,
    status character varying(16) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: expense_allocations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.expense_allocations (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    expense_id uuid NOT NULL,
    member_id uuid NOT NULL,
    amount numeric(18,2) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: expense_categories; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.expense_categories (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    name character varying(100) NOT NULL,
    parent_id uuid,
    is_default boolean NOT NULL,
    status character varying(16) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: expenses; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.expenses (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    paid_by_member_id uuid,
    beneficiary_member_id uuid,
    category_id uuid NOT NULL,
    amount numeric(18,2) NOT NULL,
    expense_date date NOT NULL,
    account_id uuid,
    merchant character varying(255),
    description text,
    is_shared boolean NOT NULL,
    is_recurring boolean NOT NULL,
    status character varying(16) NOT NULL,
    reversal_of_id uuid,
    reversed_at timestamp with time zone,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: family_members; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.family_members (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    user_id uuid,
    workspace_member_id uuid,
    name character varying(255) NOT NULL,
    relation character varying(16) NOT NULL,
    status character varying(16) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: goal_contributions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.goal_contributions (
    id uuid NOT NULL,
    goal_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid NOT NULL,
    contribution_date date NOT NULL,
    amount numeric(18,2) NOT NULL,
    status character varying(16) DEFAULT 'recorded'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: income_sources; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.income_sources (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    received_by_member_id uuid,
    name character varying(255) NOT NULL,
    income_type character varying(24) NOT NULL,
    default_account_id uuid,
    frequency character varying(16) NOT NULL,
    status character varying(16) NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: income_transactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.income_transactions (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    source_id uuid,
    received_by_member_id uuid,
    name character varying(255) NOT NULL,
    income_type character varying(24) NOT NULL,
    amount numeric(18,2) NOT NULL,
    currency character varying(8) NOT NULL,
    expected_date date,
    received_date date,
    account_id uuid,
    status character varying(16) NOT NULL,
    reversal_of_id uuid,
    reversed_at timestamp with time zone,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: insurance_policies; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.insurance_policies (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    member_id uuid,
    insured_member_ids jsonb DEFAULT '[]'::jsonb,
    provider character varying(255) NOT NULL,
    policy_name character varying(255) NOT NULL,
    policy_type character varying(32) NOT NULL,
    reference_number character varying(100),
    sum_assured numeric(18,2),
    coverage_amount numeric(18,2),
    premium_amount numeric(18,2) NOT NULL,
    premium_frequency character varying(16) NOT NULL,
    premium_due_date integer,
    start_date date NOT NULL,
    end_date date,
    nominee_name character varying(255),
    nominee_relationship character varying(100),
    payment_account_id uuid,
    status character varying(16) DEFAULT 'active'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: investments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.investments (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    member_id uuid,
    investment_name character varying(255) NOT NULL,
    institution character varying(255),
    investment_type character varying(32) NOT NULL,
    reference_number character varying(100),
    invested_amount numeric(18,2) NOT NULL,
    current_value numeric(18,2) NOT NULL,
    purchase_date date NOT NULL,
    maturity_date date,
    interest_rate numeric(6,4),
    status character varying(16) DEFAULT 'active'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: loan_balance_overrides; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.loan_balance_overrides (
    id uuid NOT NULL,
    loan_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    effective_date date NOT NULL,
    balance numeric(18,2) NOT NULL,
    source character varying(255),
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: loan_payments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.loan_payments (
    id uuid NOT NULL,
    loan_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid NOT NULL,
    payment_date date NOT NULL,
    total_amount numeric(18,2) NOT NULL,
    principal_amount numeric(18,2) NOT NULL,
    interest_amount numeric(18,2) NOT NULL,
    status character varying(16) DEFAULT 'recorded'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: loan_prepayments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.loan_prepayments (
    id uuid NOT NULL,
    loan_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid NOT NULL,
    payment_date date NOT NULL,
    amount numeric(18,2) NOT NULL,
    status character varying(16) DEFAULT 'recorded'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: loan_rate_changes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.loan_rate_changes (
    id uuid NOT NULL,
    loan_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    old_rate numeric(6,4) NOT NULL,
    new_rate numeric(6,4) NOT NULL,
    effective_date date NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: loans; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.loans (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    member_id uuid,
    lender character varying(255) NOT NULL,
    loan_name character varying(255) NOT NULL,
    loan_type character varying(32) NOT NULL,
    reference_number character varying(100),
    original_principal numeric(18,2) NOT NULL,
    disbursed_amount numeric(18,2),
    current_rate numeric(6,4) NOT NULL,
    rate_type character varying(16) NOT NULL,
    tenure_months integer NOT NULL,
    start_date date NOT NULL,
    first_emi_date date,
    emi_due_day integer,
    emi_amount numeric(18,2),
    processing_fee numeric(18,2),
    outstanding_principal numeric(18,2) NOT NULL,
    status character varying(16) DEFAULT 'active'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: mf_nav_history; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.mf_nav_history (
    id uuid NOT NULL,
    folio_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    nav_date date NOT NULL,
    nav numeric(18,4) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: mf_transactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.mf_transactions (
    id uuid NOT NULL,
    folio_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid,
    transaction_date date NOT NULL,
    transaction_type character varying(32) NOT NULL,
    units numeric(18,6) NOT NULL,
    nav numeric(18,4) NOT NULL,
    amount numeric(18,2) NOT NULL,
    status character varying(16) DEFAULT 'recorded'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: mutual_fund_folios; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.mutual_fund_folios (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    member_id uuid,
    fund_name character varying(255) NOT NULL,
    amfi_code character varying(50),
    folio_number character varying(100),
    fund_type character varying(32) NOT NULL,
    status character varying(16) DEFAULT 'active'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: policy_payments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.policy_payments (
    id uuid NOT NULL,
    policy_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid NOT NULL,
    payment_date date NOT NULL,
    amount numeric(18,2) NOT NULL,
    period_from date,
    period_to date,
    status character varying(16) DEFAULT 'recorded'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: savings_goals; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.savings_goals (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    member_id uuid,
    goal_name character varying(255) NOT NULL,
    description text,
    target_amount numeric(18,2) NOT NULL,
    target_date date NOT NULL,
    status character varying(16) DEFAULT 'active'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: sips; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sips (
    id uuid NOT NULL,
    folio_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    account_id uuid,
    amount numeric(18,2) NOT NULL,
    frequency character varying(16) NOT NULL,
    start_date date NOT NULL,
    end_date date,
    sip_date integer,
    status character varying(16) DEFAULT 'active'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: transfers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.transfers (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    from_account_id uuid NOT NULL,
    to_account_id uuid NOT NULL,
    amount numeric(18,2) NOT NULL,
    transfer_date date NOT NULL,
    description text,
    status character varying(16) NOT NULL,
    reversal_of_id uuid,
    reversed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    email character varying(255) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(255) NOT NULL,
    timezone character varying(64) NOT NULL,
    currency character varying(8) NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    is_superadmin boolean DEFAULT false NOT NULL
);


--
-- Name: workspace_invitations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.workspace_invitations (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    email character varying(255) NOT NULL,
    role character varying(16) NOT NULL,
    token character varying(128) NOT NULL,
    status character varying(16) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: workspace_members; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.workspace_members (
    id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    user_id uuid NOT NULL,
    role character varying(16) NOT NULL,
    member_relation character varying(16) NOT NULL,
    status character varying(16) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: workspaces; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.workspaces (
    id uuid NOT NULL,
    name character varying(255) NOT NULL,
    type character varying(16) NOT NULL,
    owner_id uuid NOT NULL,
    currency character varying(8) NOT NULL,
    timezone character varying(64) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Data for Name: account_balance_snapshots; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.account_balance_snapshots (id, workspace_id, account_id, balance, effective_date, source, note, created_at, ref_type, ref_id) FROM stdin;
\.


--
-- Data for Name: accounts; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.accounts (id, workspace_id, owner_member_id, name, institution, account_type, currency, opening_balance, current_balance, masked_identifier, is_shared, status, notes, created_at, updated_at) FROM stdin;
7d4b2068-695c-4f3b-9fb7-b37167f05ef5	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	HDFC Savings	HDFC Bank	savings	INR	150000.00	245000.00	xxxx4821	f	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
c65d022d-9e5c-4dc4-897b-f0e9199f9601	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	SBI Salary Account	State Bank of India	salary	INR	50000.00	82000.00	xxxx7731	f	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
dbf66d80-7c7c-47cc-bc58-6157432e5f48	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	ICICI Savings – Priya	ICICI Bank	savings	INR	80000.00	135000.00	xxxx2290	f	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
3dd19e82-b682-4337-811a-056208442eee	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Cash Wallet	\N	cash_wallet	INR	5000.00	8500.00	\N	f	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.alembic_version (version_num) FROM stdin;
c9e1f2a3b4d5
\.


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.audit_logs (id, workspace_id, actor_user_id, entity_type, entity_id, action, changes, created_at) FROM stdin;
\.


--
-- Data for Name: budget_categories; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.budget_categories (id, workspace_id, budget_id, category_id, limit_amount, created_at, updated_at) FROM stdin;
1b169aed-6c78-48bb-b521-5729b92067cb	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	2fa8429c-388d-481d-bdbb-be9ef181fde1	10000.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
8ac04cb5-a281-4389-979c-3719f74308d5	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
88ca399f-1843-4529-971b-fcb66c85b807	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	9aa596d5-866b-4080-9b09-1fe02be9fed7	4000.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
531d0e5e-d802-4031-ad34-c72066983c62	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	4500.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
df65154b-00ed-4ef0-b613-2b7d0a307d88	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	a003105c-df2a-4702-945d-dab96ea0f929	2000.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
c7b15caf-cce3-49dc-8b39-917aa8a638ee	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	26dba9ef-8b6a-47ed-a811-fda005ea6e92	1500.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
b5e1fb0e-f6e9-4343-8632-088d58823cae	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	6e690920-029d-4ec4-8771-4fe945df54de	3000.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ff03576c-8463-4234-ab4c-2b41e2db705a	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	2ec7842c-6a00-46e1-be3a-fad7be7e0689	a016fe26-fdae-49a3-a71c-03c261d77600	5000.00	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: budgets; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.budgets (id, workspace_id, name, period_type, period_start, overall_limit, carry_forward, alert_thresholds, status, created_at, updated_at) FROM stdin;
d01ee4a2-70be-4fa1-bc3e-fa853a196928	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Dec 2006	month	2026-12-07	90000.00	f	[70, 90, 100]	active	2026-12-02 18:25:12.995764+05:30	2026-12-02 18:25:12.995764+05:30
2ec7842c-6a00-46e1-be3a-fad7be7e0689	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	December 2026 Budget	month	2026-12-01	150000.00	f	[70, 90, 100]	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: dismissed_notifications; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.dismissed_notifications (id, workspace_id, user_id, alert_key, dismissed_at) FROM stdin;
\.


--
-- Data for Name: documents; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.documents (id, workspace_id, uploaded_by, entity_type, entity_id, original_filename, stored_filename, mime_type, file_size, status, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: expense_allocations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.expense_allocations (id, workspace_id, expense_id, member_id, amount, created_at) FROM stdin;
\.


--
-- Data for Name: expense_categories; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.expense_categories (id, workspace_id, name, parent_id, is_default, status, created_at, updated_at) FROM stdin;
8ebcd2b0-4ca3-4c2c-bf9a-d81d3ce65164	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Grocery	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
ab5c00c7-236d-4dff-ba6b-851dfec59a81	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Food and dining	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
12a8483d-70e3-47c9-9d5b-4800f2cc20b6	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Rent	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
9da1a317-107c-4925-b265-cda8dbfdd1af	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Electricity	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
129d20f3-5d4a-4072-a3fe-b8d0d51522d4	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Water	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
ef1ea904-6ddc-43cb-b086-eacc2bf2e3df	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Gas	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
5f5f4b0e-1524-4e1c-bf18-c6d74ee41897	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Mobile and internet	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
42edfbf2-6adc-44d4-ae16-843f1ffbac19	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Fuel	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
5305bae0-7535-41db-97d4-de7a50fd3260	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Transport	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
a023f7d3-8092-470d-a8a9-2a23a895c2ec	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Medical	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
634aaa59-5d92-4797-a114-513ec31210e4	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Education	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
17cdf78e-f8ff-43b5-8624-04c1df432466	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	School fees	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
ff3bf4a3-b44b-4ac4-af61-e406aeae86e4	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Shopping	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
ef144b59-f213-4a05-bf53-b489e9ba2d73	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Entertainment	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
b0f150b5-708d-4d5d-bee1-b6a4fad38a5f	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Travel	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
4bae0503-e982-46ab-aff4-e784c5a8906d	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Household maintenance	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
b8447df9-9fd4-443a-ba35-83e1a3812f5f	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Personal care	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
c1d92d79-157e-42e6-a6c8-d7d1f40d8867	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Donations	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
07311efc-a6a2-4c52-83ac-086fdfbe73c6	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	Other	\N	t	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
fa166284-279e-41eb-b9b3-d62bb7de4955	81402729-3a8e-46fd-8602-ac90aad2da09	Grocery	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
c511cf32-9505-4e11-9caa-9c08acc96f69	81402729-3a8e-46fd-8602-ac90aad2da09	Food and dining	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
b339d9a9-0880-43a9-8d82-ae71d0762f1b	81402729-3a8e-46fd-8602-ac90aad2da09	Rent	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
ac8531bc-b43c-47f5-884a-51c3d45ee6b1	81402729-3a8e-46fd-8602-ac90aad2da09	Electricity	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
4a121e11-2f02-415b-990e-13a0c3eba7bf	81402729-3a8e-46fd-8602-ac90aad2da09	Water	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
b7720ed9-36ce-4915-a1fb-8bdf2dbdb6ea	81402729-3a8e-46fd-8602-ac90aad2da09	Gas	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
33afd0ce-af90-40c2-a8f6-0d1bce4d94dd	81402729-3a8e-46fd-8602-ac90aad2da09	Mobile and internet	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
5b8a714c-979e-453b-9feb-608a6fb1f401	81402729-3a8e-46fd-8602-ac90aad2da09	Fuel	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
cd659c03-519b-4552-954a-0c3237843992	81402729-3a8e-46fd-8602-ac90aad2da09	Transport	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
e3c28fd7-257a-4a65-8272-23b4b002b58b	81402729-3a8e-46fd-8602-ac90aad2da09	Medical	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
b0496adc-8a4b-42b7-a336-8b9a0f01707f	81402729-3a8e-46fd-8602-ac90aad2da09	Education	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
40ae4257-fc6c-479b-a6d6-7e90cfb08010	81402729-3a8e-46fd-8602-ac90aad2da09	School fees	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
4c73fad5-fd66-45a2-af98-4012b9f934df	81402729-3a8e-46fd-8602-ac90aad2da09	Shopping	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
76437f91-7b1d-4b43-ab8e-4f423ea4f750	81402729-3a8e-46fd-8602-ac90aad2da09	Entertainment	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
6b1c5187-1669-434d-82b8-dbe0a1664b17	81402729-3a8e-46fd-8602-ac90aad2da09	Travel	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
ee98003f-4f67-498a-8a32-fb45b8e71170	81402729-3a8e-46fd-8602-ac90aad2da09	Household maintenance	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
9bef4325-fc6c-428b-9079-cca0daeeb277	81402729-3a8e-46fd-8602-ac90aad2da09	Personal care	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
2bda8bd4-c4bb-4edf-8f19-5ebd89f7b2d9	81402729-3a8e-46fd-8602-ac90aad2da09	Donations	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
fb1d19ac-f42e-4ac8-ac38-ff4c364d40e9	81402729-3a8e-46fd-8602-ac90aad2da09	Other	\N	t	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
66fa5ad9-eace-4f34-b03c-1d400703a53b	e37ea183-fa9d-47a7-87df-75295072db38	Grocery	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
d074c1fd-8ae9-4c3e-9ea3-6173a1e52792	e37ea183-fa9d-47a7-87df-75295072db38	Food and dining	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
652a0972-067b-4c9d-b47e-b1e445e9e77a	e37ea183-fa9d-47a7-87df-75295072db38	Rent	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
1737ae85-4c6c-4914-9b37-07ccb1097b3d	e37ea183-fa9d-47a7-87df-75295072db38	Electricity	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
d40e544b-148b-4321-b288-4d07c5f1c4b1	e37ea183-fa9d-47a7-87df-75295072db38	Water	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
8817dbf4-5458-49b9-aa32-1e311f8e3bfe	e37ea183-fa9d-47a7-87df-75295072db38	Gas	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
2de906f9-c543-4589-87b3-d749fd6bb85c	e37ea183-fa9d-47a7-87df-75295072db38	Mobile and internet	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
f6b8dad4-0afd-4251-ab44-6cd5796707b0	e37ea183-fa9d-47a7-87df-75295072db38	Fuel	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
5b762909-ede3-4854-812f-305961d4d99e	e37ea183-fa9d-47a7-87df-75295072db38	Transport	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
fc8c4d0e-10f8-4d8f-a427-9f6f8f786644	e37ea183-fa9d-47a7-87df-75295072db38	Medical	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
b6db29be-2683-4977-9eca-f3a69827851d	e37ea183-fa9d-47a7-87df-75295072db38	Education	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
1c40037b-1efd-4173-b6f1-870d616a57a4	e37ea183-fa9d-47a7-87df-75295072db38	School fees	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
4ae29eb3-9f7e-45a6-afab-ede5b628389c	e37ea183-fa9d-47a7-87df-75295072db38	Shopping	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
3cedfced-4ff1-40c7-bc38-a308c59012a3	e37ea183-fa9d-47a7-87df-75295072db38	Entertainment	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
048235e6-74c7-4a7d-b428-03ed1597096b	e37ea183-fa9d-47a7-87df-75295072db38	Travel	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
9057db4e-b536-4d8d-9b22-2f06a3715d1a	e37ea183-fa9d-47a7-87df-75295072db38	Household maintenance	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
e7376dd6-d3e8-47f8-a926-56b959edb6b1	e37ea183-fa9d-47a7-87df-75295072db38	Personal care	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
07a7ae4f-6441-483e-ba34-aefeceb1f08d	e37ea183-fa9d-47a7-87df-75295072db38	Donations	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
57b9ffbf-150d-4503-a386-09ee84f23b38	e37ea183-fa9d-47a7-87df-75295072db38	Other	\N	t	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
cbe31abd-0887-4535-99d9-d5bb22eb28cf	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Grocery	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
11d771c6-bafd-4d79-9afa-f1c0bec7beb3	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Food and dining	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
99029286-50f8-4b2f-bf69-6b27ccdf44b2	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Rent	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
f2559829-ffa4-4808-beab-e62ca9880084	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Electricity	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
350c2b94-2410-4640-9fcb-7222bea760f4	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Water	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
ed381b26-ebb4-46a5-a118-2a89d9d51e51	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Gas	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
659b9a4a-025d-436f-b352-2fde33bc83cb	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Mobile and internet	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
48f40b30-9310-4532-81d7-06ac78ecae5e	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Fuel	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
8239a129-b6b0-491a-ada9-377bb1968dad	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Transport	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
10ef4e47-88dd-4167-a963-2d0c1d35f2a4	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Medical	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
84179f64-71b3-47b0-93d0-fea8d26b80b9	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Education	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
1680ee59-9480-41ef-b847-9d6c6edcca5b	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	School fees	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
989d5243-f4d3-406c-81b4-ecea6f521895	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Shopping	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
f1bf4797-8066-46e8-873f-416536a99166	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Entertainment	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
b1544478-8d02-4a90-8b27-9e59a3989f49	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Travel	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
ec3d3364-e17e-411c-9e8d-8d31a8a438a2	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Household maintenance	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
3f2dab66-0965-491f-abc1-9dd1dcb963a7	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Personal care	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
b6751f0c-ba21-484f-9910-ad5ac0223ce7	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Donations	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
d03aeb02-e7c1-4d0b-9d64-83da4f4764fa	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	Other	\N	t	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
048e1355-9e25-4b7c-8813-870b6bc12eb4	07380379-e79c-42b8-b1cf-8661d505e105	Grocery	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
947e9c9a-9089-42e4-98eb-e2a7363a156d	07380379-e79c-42b8-b1cf-8661d505e105	Food and dining	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
164e73e8-9348-4fa7-a698-781cce56a8f9	07380379-e79c-42b8-b1cf-8661d505e105	Rent	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
69b501b3-8120-4768-9ec0-2cc74e87bf97	07380379-e79c-42b8-b1cf-8661d505e105	Electricity	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
3e6847e8-63ea-4a96-9609-55825b906bb2	07380379-e79c-42b8-b1cf-8661d505e105	Water	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
7541a3e9-9a52-4982-9542-57c7829dadda	07380379-e79c-42b8-b1cf-8661d505e105	Gas	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
03f1ef36-4ce0-4b83-87b2-a178e4efaf3c	07380379-e79c-42b8-b1cf-8661d505e105	Mobile and internet	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
c33e0bdf-3599-46a2-8f90-6423b6b95131	07380379-e79c-42b8-b1cf-8661d505e105	Fuel	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
a340d679-26b2-4d10-b479-f46cb98a1c3f	07380379-e79c-42b8-b1cf-8661d505e105	Transport	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
342ac733-1b5b-4844-b131-d767e54baef9	07380379-e79c-42b8-b1cf-8661d505e105	Medical	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
f1ef9b85-b81f-4fc3-acec-ea3287937b10	07380379-e79c-42b8-b1cf-8661d505e105	Education	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
fa95b3fe-275a-4ba1-b693-51987d815223	07380379-e79c-42b8-b1cf-8661d505e105	School fees	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
20da783d-bbdc-44fd-93d0-414b6802e83f	07380379-e79c-42b8-b1cf-8661d505e105	Shopping	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
13efb4d8-ae2e-493e-b56b-fca77aa496da	07380379-e79c-42b8-b1cf-8661d505e105	Entertainment	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
b9795476-99f2-4117-b34e-598233e9a865	07380379-e79c-42b8-b1cf-8661d505e105	Travel	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
c866811a-0a0c-47ee-8b80-f97c957ed247	07380379-e79c-42b8-b1cf-8661d505e105	Household maintenance	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
9277cd99-5265-4d05-a226-2c55721f4bbb	07380379-e79c-42b8-b1cf-8661d505e105	Personal care	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
7ed972e0-54d8-43d2-8c45-b19abd7a8ea7	07380379-e79c-42b8-b1cf-8661d505e105	Donations	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
0969bc39-71dd-44c6-b87a-9a666cc70560	07380379-e79c-42b8-b1cf-8661d505e105	Other	\N	t	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
2fa8429c-388d-481d-bdbb-be9ef181fde1	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Food & Groceries	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
cda703c6-ccdc-4c94-9fd6-4373863f1305	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Rent	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
9aa596d5-866b-4080-9b09-1fe02be9fed7	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Transport	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Utilities	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
6e690920-029d-4ec4-8771-4fe945df54de	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Health & Medical	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a016fe26-fdae-49a3-a71c-03c261d77600	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Education	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a003105c-df2a-4702-945d-dab96ea0f929	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Dining Out	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
26dba9ef-8b6a-47ed-a811-fda005ea6e92	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Entertainment	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e7362006-d8a2-471c-a189-2ae9fd004c33	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Clothing	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
fe2cddab-f47b-42b4-81d3-af0ef3d39d56	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Miscellaneous	\N	f	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: expenses; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.expenses (id, workspace_id, paid_by_member_id, beneficiary_member_id, category_id, amount, expense_date, account_id, merchant, description, is_shared, is_recurring, status, reversal_of_id, reversed_at, notes, created_at, updated_at) FROM stdin;
3d130bc2-0766-495c-9b04-ca119cd0ca4c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-07-01	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	House Rent	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a506a208-bf1b-45aa-b55f-96d0cece13a9	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	2fa8429c-388d-481d-bdbb-be9ef181fde1	8500.00	2026-07-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Monthly Groceries	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
bae286d6-4570-4e9b-a469-75615f377148	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	2800.00	2026-07-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Electricity Bill	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
b76b1254-078c-41d9-9f2d-578ca9a44b71	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1200.00	2026-07-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Internet + Mobile	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
858ade03-14ed-4988-922c-4340be711a5b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	9aa596d5-866b-4080-9b09-1fe02be9fed7	3500.00	2026-07-15	3dd19e82-b682-4337-811a-056208442eee	\N	Fuel & Commute	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a88044c3-a36d-42c5-b750-137739f8ae6e	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	a003105c-df2a-4702-945d-dab96ea0f929	2200.00	2026-07-20	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Family Dining Out	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e5abfaa1-16d6-4df9-a3d2-0ab069419f73	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-08-01	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	House Rent	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ab36b165-4b65-46bf-95a1-5a2d4e3f890a	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	2fa8429c-388d-481d-bdbb-be9ef181fde1	8500.00	2026-08-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Monthly Groceries	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
09231d0f-60df-4f43-b99d-11a726e77048	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	2800.00	2026-08-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Electricity Bill	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
2782902a-26cb-4e6a-9d24-e165de55d70b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1200.00	2026-08-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Internet + Mobile	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
207b6347-afea-4d95-a314-df60e0cdd760	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	9aa596d5-866b-4080-9b09-1fe02be9fed7	3500.00	2026-08-15	3dd19e82-b682-4337-811a-056208442eee	\N	Fuel & Commute	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
7c320449-58ea-4d69-a3cc-3b0dd6f4b7f8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	a003105c-df2a-4702-945d-dab96ea0f929	2200.00	2026-08-20	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Family Dining Out	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e258fd0b-f26f-4520-a859-b661a1d2de6f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-09-01	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	House Rent	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
0c211c18-9e5d-418c-9c02-28278c3bd78b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	2fa8429c-388d-481d-bdbb-be9ef181fde1	8500.00	2026-09-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Monthly Groceries	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
5002593c-4928-43a1-94a8-339658c0f6ff	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	2800.00	2026-09-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Electricity Bill	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
156b0565-8760-4666-8318-a8e4fcb0b228	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1200.00	2026-09-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Internet + Mobile	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
9e2ce229-2677-4b37-b026-0f1c2793878d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	9aa596d5-866b-4080-9b09-1fe02be9fed7	3500.00	2026-09-15	3dd19e82-b682-4337-811a-056208442eee	\N	Fuel & Commute	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
609a62a9-7a0f-42a7-8f1f-17dffcb38390	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	a003105c-df2a-4702-945d-dab96ea0f929	2200.00	2026-09-20	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Family Dining Out	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
72152c70-2b55-4203-9de0-fda040e0cd85	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-10-01	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	House Rent	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
df516c65-4f92-48db-98f4-368254b5e766	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	2fa8429c-388d-481d-bdbb-be9ef181fde1	8500.00	2026-10-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Monthly Groceries	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ce89b20f-1cef-4e86-a31f-5e63b8989a36	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	2800.00	2026-10-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Electricity Bill	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
bb4f511e-8d0f-48c8-8b2d-c8dabe0e3f36	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1200.00	2026-10-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Internet + Mobile	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
2243c2a4-e141-4da6-a6ab-8e8999e3ae38	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	9aa596d5-866b-4080-9b09-1fe02be9fed7	3500.00	2026-10-15	3dd19e82-b682-4337-811a-056208442eee	\N	Fuel & Commute	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
05d4c4cb-ae15-423d-b32a-54fed995eeaf	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	a003105c-df2a-4702-945d-dab96ea0f929	2200.00	2026-10-20	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Family Dining Out	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
19ff07aa-aa26-4079-853f-86ed7d2e3cad	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-11-01	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	House Rent	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
7b5971f2-d093-4a91-aa43-ae27a7406e8b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	2fa8429c-388d-481d-bdbb-be9ef181fde1	8500.00	2026-11-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Monthly Groceries	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
6c737c0a-1ce9-4e2d-9034-cdf450d72dca	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	2800.00	2026-11-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Electricity Bill	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
8c0e6010-7988-41ad-a882-ecf16fd49c8d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1200.00	2026-11-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Internet + Mobile	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
93ab92fc-9129-4083-a7f6-c0cb956c2851	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	9aa596d5-866b-4080-9b09-1fe02be9fed7	3500.00	2026-11-15	3dd19e82-b682-4337-811a-056208442eee	\N	Fuel & Commute	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
f55c8563-ef72-4a38-aaec-b07940138076	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	a003105c-df2a-4702-945d-dab96ea0f929	2200.00	2026-11-20	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Family Dining Out	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
04aa7d86-90dc-4007-870a-5030b93ed14f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2026-12-01	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	House Rent	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a986e7ae-5ad3-49ea-ac05-4d45dc380a79	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	2fa8429c-388d-481d-bdbb-be9ef181fde1	8500.00	2026-12-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Monthly Groceries	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
6d3269d9-62bf-4296-9c34-f3f506cc0e75	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	2800.00	2026-12-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Electricity Bill	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e10b9e7f-5b09-483e-a7dc-74d658c6737a	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	353fb4e3-7b8a-4519-94c0-b95c5fe69b8f	1200.00	2026-12-10	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	Internet + Mobile	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
4022379e-4c52-426e-99ad-73533994b4ce	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	9aa596d5-866b-4080-9b09-1fe02be9fed7	3500.00	2026-12-15	3dd19e82-b682-4337-811a-056208442eee	\N	Fuel & Commute	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e4c73b60-c9a3-4a36-9a71-c5e354326ed2	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	a003105c-df2a-4702-945d-dab96ea0f929	2200.00	2026-12-20	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Family Dining Out	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
f4c80cef-0c78-4c1b-8998-fb9296f94028	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	0d0a1483-fc0e-4cc8-836e-af70415cd0c7	a016fe26-fdae-49a3-a71c-03c261d77600	18000.00	2026-07-10	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Arjun School Fees Q3	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
2f1dd4a5-6831-41da-bb71-602494399106	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	11792122-2f67-4189-a59b-56adc2fb871c	a016fe26-fdae-49a3-a71c-03c261d77600	15000.00	2026-07-10	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Ananya School Fees Q3	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
b666c41a-4c41-4563-9b31-7ad704bf6d66	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	0d0a1483-fc0e-4cc8-836e-af70415cd0c7	a016fe26-fdae-49a3-a71c-03c261d77600	18000.00	2026-10-10	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Arjun School Fees Q4	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
cfcdbac1-f4b9-40bc-9ff1-2ec9fa1c3331	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	11792122-2f67-4189-a59b-56adc2fb871c	a016fe26-fdae-49a3-a71c-03c261d77600	15000.00	2026-10-10	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Ananya School Fees Q4	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
202955d7-1816-4539-9c23-1e2ca5f37350	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	6e690920-029d-4ec4-8771-4fe945df54de	1500.00	2026-08-20	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Doctor Consultation	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
51f0ffbc-2d1b-423f-9818-27401a79d1cf	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	6e690920-029d-4ec4-8771-4fe945df54de	800.00	2026-10-12	3dd19e82-b682-4337-811a-056208442eee	\N	Medicine & Pharmacy	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
4009314a-1040-407b-9885-45c13d07a0f7	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	26dba9ef-8b6a-47ed-a811-fda005ea6e92	800.00	2026-07-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	\N	OTT Subscriptions	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e2f9c07d-eabb-4791-aec6-4103a94852b3	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	26dba9ef-8b6a-47ed-a811-fda005ea6e92	1600.00	2026-08-14	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Movie Tickets	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
614aa71c-7c0b-4715-8602-24a101ec4ce7	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	e7362006-d8a2-471c-a189-2ae9fd004c33	12000.00	2026-10-25	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Diwali Shopping	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
fa0ef6bf-b342-44a9-84c3-9dba2e102bb2	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	e7362006-d8a2-471c-a189-2ae9fd004c33	3500.00	2026-07-02	3dd19e82-b682-4337-811a-056208442eee	\N	Kids School Uniforms	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
bbb768bf-3d2b-4c7a-ba62-ede4c5943440	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	fe2cddab-f47b-42b4-81d3-af0ef3d39d56	6500.00	2026-09-18	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	\N	Home Repair	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
80e750c0-badd-4080-bdad-ceed81902b9c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	\N	fe2cddab-f47b-42b4-81d3-af0ef3d39d56	5000.00	2026-11-15	dbf66d80-7c7c-47cc-bc58-6157432e5f48	\N	Gift – Sister's Wedding	f	f	paid	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
b6e20bcc-78f1-454d-aaf8-fdd7259c8597	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	\N	cda703c6-ccdc-4c94-9fd6-4373863f1305	22000.00	2027-01-01	\N	\N	House Rent – Jan 2027	f	f	planned	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: family_members; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.family_members (id, workspace_id, user_id, workspace_member_id, name, relation, status, created_at, updated_at) FROM stdin;
176fd67a-c10e-4186-bf8c-165cbcc2f103	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	ed8876a7-0096-4676-9b32-e6d6fb3bc82b	dbf6d02a-0eac-476d-8529-6f738fd4fcb1	vinod	self	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
4b9d59e9-d66f-4a34-9b26-35221ef0f049	81402729-3a8e-46fd-8602-ac90aad2da09	02e8611e-1c00-405d-92dd-d2f193d96fe2	2a56eacb-0481-4d8f-93af-a7b5505f5925	X	self	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
bf3ba2fe-bac5-438b-88da-ced17a8d017d	e37ea183-fa9d-47a7-87df-75295072db38	d98daac1-b7a6-4700-8735-cedcda4f469e	d2b77976-9ef8-4bd7-ba5e-e36f2a0150ee	X	self	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
a432e2e9-dac0-4056-a04e-6580a1e10c93	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	6e2521b1-3dc2-4e69-99d0-dea736f12567	17d25e5f-ccda-42ff-982c-e4f02194825f	T	self	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
47eab042-6078-4215-9508-0bbac4a7992e	07380379-e79c-42b8-b1cf-8661d505e105	f4c25d31-36b5-4f08-8d6a-f01bae15966b	c9db6fef-2cef-4299-879d-83b5eea077b0	T	self	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
05231b26-81cc-4b9a-b343-e75bbb888dce	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	038af333-e53f-4a73-8a56-19125baaf6bc	9d803fc2-3744-4b93-afcc-c6014a678469	Vinod Sharma	self	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	\N	Priya Sharma	spouse	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
0d0a1483-fc0e-4cc8-836e-af70415cd0c7	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	\N	Arjun Sharma	child	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
11792122-2f67-4189-a59b-56adc2fb871c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	\N	Ananya Sharma	child	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: goal_contributions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.goal_contributions (id, goal_id, workspace_id, account_id, contribution_date, amount, status, notes, created_at) FROM stdin;
dcd8925f-73ed-4bb1-8e41-3e0dd827e31a	5b28f741-9249-4d15-b549-f7b0157d646c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-07-25	15000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
83ef2f35-d2bf-4d85-9f5b-acdd2a16e23c	5b28f741-9249-4d15-b549-f7b0157d646c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-08-25	15000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
7d6c3dc2-1b86-4923-bc62-bfee38490370	5b28f741-9249-4d15-b549-f7b0157d646c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-09-25	15000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
aa94077f-334b-4636-a0e4-b197da4314a1	5b28f741-9249-4d15-b549-f7b0157d646c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-10-25	15000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
afda07f2-540f-4205-adc0-571a2ef47182	5b28f741-9249-4d15-b549-f7b0157d646c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-11-25	15000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
51588664-fb10-4a0a-a550-70e9db0db356	54104dca-61c8-400b-b180-292e5932cd98	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-10-25	10000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
cf69baea-d8ab-440d-acfb-78346a3c3520	54104dca-61c8-400b-b180-292e5932cd98	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-11-25	10000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
204b8596-5e2c-4a87-b490-5a502d7b2ae5	54104dca-61c8-400b-b180-292e5932cd98	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-12-25	10000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
06e9a9fd-669a-43d4-988a-cce97c00ee0b	b8ce6a35-f079-4674-9b67-5836a25eaa2d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-07-28	8000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
9e577b87-d0ae-4481-ab7e-8d1d0ad83ad4	b8ce6a35-f079-4674-9b67-5836a25eaa2d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-08-28	8000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
cca9bf36-0ad7-4eec-acb8-e81b8562efb1	b8ce6a35-f079-4674-9b67-5836a25eaa2d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-09-28	8000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
a596b4ac-c0fc-47c5-b1e1-d07d010613eb	b8ce6a35-f079-4674-9b67-5836a25eaa2d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-10-28	8000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
9ad599f3-06d2-4e0e-b580-21795dedbcb4	beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-07-25	20000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
077b46bb-630e-4caf-a61d-9f513747ecd0	beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-08-25	20000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
d7f7fb76-052a-4a69-89a9-ec27a0bb33f4	beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-09-25	20000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
ea3bc624-9761-457f-b0e7-5ce80f16a954	beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-10-25	20000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
b1ceab90-2e99-4823-b718-26f5563aa147	beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-11-25	20000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
8f9bab36-fe91-442b-9ea2-54ef2022233a	beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-12-25	20000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: income_sources; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.income_sources (id, workspace_id, received_by_member_id, name, income_type, default_account_id, frequency, status, notes, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: income_transactions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.income_transactions (id, workspace_id, source_id, received_by_member_id, name, income_type, amount, currency, expected_date, received_date, account_id, status, reversal_of_id, reversed_at, notes, created_at, updated_at) FROM stdin;
953d8010-1614-4afb-95f1-22633c4d71c5	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	\N	\N	Salary	salary	100000.00	INR	\N	\N	\N	expected	\N	\N	\N	2026-12-02 18:24:03.177608+05:30	2026-12-02 18:24:03.177608+05:30
01472a98-11c0-45cc-857e-380d71e6af64	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Monthly Salary – 2026-07	salary	95000.00	INR	2026-07-01	2026-07-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
aa22bb24-0c64-41db-b9a9-27695349a45f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Priya Salary – 2026-07	salary	55000.00	INR	2026-07-01	2026-07-01	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
02391b29-5028-413d-b9e5-dfb547eb4dd4	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Monthly Salary – 2026-08	salary	95000.00	INR	2026-08-01	2026-08-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
adc78cde-2c53-42ad-934b-74352cf904b0	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Priya Salary – 2026-08	salary	55000.00	INR	2026-08-01	2026-08-01	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
010e4473-8263-437b-bfcc-7c9d69a35935	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Monthly Salary – 2026-09	salary	95000.00	INR	2026-09-01	2026-09-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
7d38943f-a604-454d-b1ba-a87e72f55ce0	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Priya Salary – 2026-09	salary	55000.00	INR	2026-09-01	2026-09-01	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
effc86c3-30ff-4748-b030-403e6259832a	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Monthly Salary – 2026-10	salary	95000.00	INR	2026-10-01	2026-10-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
51df7d7b-c4cc-4760-9b7e-a0e2dd8c74e4	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Priya Salary – 2026-10	salary	55000.00	INR	2026-10-01	2026-10-01	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
3642ddc0-2faf-42ba-ac1a-b655ddc9172a	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Monthly Salary – 2026-11	salary	95000.00	INR	2026-11-01	2026-11-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
9c6ec67a-bd47-4383-8fde-a76d20ca0b3d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Priya Salary – 2026-11	salary	55000.00	INR	2026-11-01	2026-11-01	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
eeec6cec-9a2b-4b6f-863b-6ebc9b44406d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Monthly Salary – 2026-12	salary	95000.00	INR	2026-12-01	2026-12-01	c65d022d-9e5c-4dc4-897b-f0e9199f9601	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
475b6319-93c7-4972-98ee-82f0f5da47a6	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Priya Salary – 2026-12	salary	55000.00	INR	2026-12-01	2026-12-01	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
1cd2469d-5eba-48c2-adc2-4005e9b1575d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	05231b26-81cc-4b9a-b343-e75bbb888dce	Freelance Web Project	freelance	35000.00	INR	\N	2026-09-15	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
393bbc03-993e-4f6f-9eac-a286a5509475	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	\N	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	Rental Income – Nov 2026	rental	12000.00	INR	\N	2026-11-05	dbf66d80-7c7c-47cc-bc58-6157432e5f48	received	\N	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: insurance_policies; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.insurance_policies (id, workspace_id, member_id, insured_member_ids, provider, policy_name, policy_type, reference_number, sum_assured, coverage_amount, premium_amount, premium_frequency, premium_due_date, start_date, end_date, nominee_name, nominee_relationship, payment_account_id, status, notes, created_at, updated_at) FROM stdin;
d9374493-5958-4f61-8258-fdc338767df0	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	[]	LIC India	LIC Jeevan Anand	lic	LIC123456789	2000000.00	\N	58000.00	yearly	4	2015-04-01	2035-04-01	Priya Sharma	Spouse	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
bab944cf-a3f3-4d7f-be29-690cdb862604	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	[]	HDFC Life	Term Life – 1 Cr	term	HDFC-TL-9988	10000000.00	\N	14200.00	yearly	6	2020-06-01	2050-06-01	Priya Sharma	Spouse	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
40ed6efe-6701-490b-a4e5-5e6b5fe2d073	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	[]	Star Health	Family Floater Health	health	SH-FAM-77231	\N	1000000.00	28500.00	yearly	1	2026-01-15	2027-01-15	\N	\N	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	active	Covers Vinod, Priya, Arjun, Ananya	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
b49afb00-835c-4648-ac4f-20cb73e96657	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	[]	Bajaj Allianz	Car Insurance – Honda City	vehicle	BA-CAR-2024-55	\N	800000.00	12800.00	yearly	6	2024-06-01	2027-06-01	\N	\N	c65d022d-9e5c-4dc4-897b-f0e9199f9601	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: investments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.investments (id, workspace_id, member_id, investment_name, institution, investment_type, reference_number, invested_amount, current_value, purchase_date, maturity_date, interest_rate, status, notes, created_at, updated_at) FROM stdin;
267fae4a-88c9-435d-b03f-c7398509975b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	PPF Account – Vinod	SBI	ppf	PPF-SBI-20134	650000.00	812000.00	2018-04-01	2033-04-01	7.1000	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
06b7b647-9834-48df-a35d-5a6894afdcdc	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	HDFC FD – 1 Year	HDFC Bank	fd	FD-HDFC-55221	200000.00	214400.00	2026-01-10	2027-01-10	7.2000	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
6b0df576-fbae-4e2e-91bf-0adf4f8ee2dc	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	PPF Account – Priya	Post Office	ppf	PPF-PO-88234	420000.00	524000.00	2020-04-01	2035-04-01	7.1000	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
88097cd2-ce1a-4e5f-a5d8-3d3bc46c70fc	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Infosys Shares	Zerodha	stock	INFY	150000.00	198000.00	2022-03-15	\N	\N	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
7e5b05bc-7045-4070-83dc-abedb587509c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Gold ETF – 50g	HDFC Securities	gold	\N	250000.00	318000.00	2021-09-01	\N	\N	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
01e0ccc4-0af7-48f0-9811-5d3352a35ee6	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	EPF – Vinod	EPFO	epf	MHBAN00123456	980000.00	1125000.00	2012-04-01	\N	8.1500	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ad40be6e-8b9d-4aec-8225-413b905dec72	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	SBI FD – 2 Year	SBI	fd	\N	100000.00	100000.00	2026-06-01	2028-06-01	7.0000	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
7f33fa3a-62f2-4596-87a0-e87be1638ea8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	11792122-2f67-4189-a59b-56adc2fb871c	Sukanya Samriddhi – Ananya	Post Office	other	SSY-2019-45678	150000.00	208000.00	2019-05-01	2033-05-01	8.2000	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: loan_balance_overrides; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.loan_balance_overrides (id, loan_id, workspace_id, effective_date, balance, source, notes, created_at) FROM stdin;
\.


--
-- Data for Name: loan_payments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.loan_payments (id, loan_id, workspace_id, account_id, payment_date, total_amount, principal_amount, interest_amount, status, notes, created_at) FROM stdin;
\.


--
-- Data for Name: loan_prepayments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.loan_prepayments (id, loan_id, workspace_id, account_id, payment_date, amount, status, notes, created_at) FROM stdin;
\.


--
-- Data for Name: loan_rate_changes; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.loan_rate_changes (id, loan_id, workspace_id, old_rate, new_rate, effective_date, notes, created_at) FROM stdin;
\.


--
-- Data for Name: loans; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.loans (id, workspace_id, member_id, lender, loan_name, loan_type, reference_number, original_principal, disbursed_amount, current_rate, rate_type, tenure_months, start_date, first_emi_date, emi_due_day, emi_amount, processing_fee, outstanding_principal, status, notes, created_at, updated_at) FROM stdin;
611e84e2-e016-425c-bbbf-69631979a45d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	HDFC Bank	Home Loan – Powai Flat	home	HL2021004512	4500000.00	\N	8.6500	floating	240	2021-04-01	2021-05-05	5	39800.00	\N	3820000.00	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
427382d4-da52-4752-852e-dfa2e3cab1bf	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	ICICI Bank	Car Loan – Honda City	car	CL2023008811	800000.00	\N	9.2000	fixed	60	2023-06-01	2023-07-10	10	16600.00	\N	534000.00	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
9c1315c7-0f3f-43c5-b8e2-f0743618633a	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	0d0a1483-fc0e-4cc8-836e-af70415cd0c7	SBI	Education Loan – Arjun Engineering	education	EL2024001234	600000.00	\N	8.1500	fixed	84	2024-08-01	2024-09-01	1	9400.00	\N	528000.00	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: mf_nav_history; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.mf_nav_history (id, folio_id, workspace_id, nav_date, nav, created_at) FROM stdin;
\.


--
-- Data for Name: mf_transactions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.mf_transactions (id, folio_id, workspace_id, account_id, transaction_date, transaction_type, units, nav, amount, status, notes, created_at) FROM stdin;
ed514c6a-f75c-47f5-9c98-341474fbd181	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-07-05	purchase	42.550000	124.1000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
732d81fa-31e6-490f-aa07-59128d42069b	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-07-05	purchase	20.120000	258.5000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
e9bcc5dc-52c2-4855-8b14-013f1f51db7c	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	2026-07-10	purchase	15.380000	203.8000	3000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
9019ff44-7e5d-434c-9f2b-f2f47e8a4c37	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-08-05	purchase	42.550000	125.0000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
84be2de6-7ab0-4e95-bbba-f5e930434e6e	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-08-05	purchase	20.120000	260.0000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
933bc752-9a1a-402f-b80c-8ef96b1b84b2	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	2026-08-10	purchase	15.380000	205.0000	3000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
5b69698c-1fd0-4e2d-bbe6-a46ce67c16ef	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-09-05	purchase	42.550000	125.9000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
a63afec6-c205-4206-a917-5a7bde137f86	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-09-05	purchase	20.120000	261.5000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
d840cd68-0578-49d1-a1cc-b6e1ff2f8d29	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	2026-09-10	purchase	15.380000	206.2000	3000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
d7a2ba5a-5c97-4062-a941-b713dab492db	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-10-05	purchase	42.550000	126.8000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
1f0cf1a4-6b4e-4dde-bcaf-4a7e86f88165	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-10-05	purchase	20.120000	263.0000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
0c835a66-ebf2-4343-a658-0cb30e0c4db6	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	2026-10-10	purchase	15.380000	207.4000	3000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
cdd9884b-b2be-4c93-a526-bfbbd12f8ce7	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-11-05	purchase	42.550000	127.7000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
fe7fdf42-2528-41e6-9cd9-bfcc322e5a9e	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-11-05	purchase	20.120000	264.5000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
d7fd7fb2-3686-40bc-bade-da203b5b66b1	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	2026-11-10	purchase	15.380000	208.6000	3000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
fcb067e4-2ba6-459a-bb74-6f87656717fe	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-12-05	purchase	42.550000	128.6000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
d2b76716-8b75-4167-b947-49ff7088a78e	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	2026-12-05	purchase	20.120000	266.0000	5000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
fa3d8272-35a1-4958-b32e-d1b7e88385c2	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	2026-12-10	purchase	15.380000	209.8000	3000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
b3e4064f-fe4e-476a-8502-99ba0d9ba811	e9517162-409d-43f7-85bb-3a1468baf89f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-08-15	purchase	2890.120000	346.0100	1000000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
92593a3c-5ea5-4b2c-b060-b9b5d6208772	e9517162-409d-43f7-85bb-3a1468baf89f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	2026-11-01	redemption	1440.600000	349.1500	502000.00	recorded	\N	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: mutual_fund_folios; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.mutual_fund_folios (id, workspace_id, member_id, fund_name, amfi_code, folio_number, fund_type, status, notes, created_at, updated_at) FROM stdin;
b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Mirae Asset Large Cap Fund – Direct Growth	118989	MIR/123456	equity	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Parag Parikh Flexi Cap Fund – Direct Growth	122639	PPFAS/789012	equity	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	a0cc9d33-f250-4be6-a44a-4ef2a57f5bb1	HDFC Mid Cap Opportunities – Direct Growth	118825	HDFC/334455	equity	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
e9517162-409d-43f7-85bb-3a1468baf89f	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	ICICI Prudential Liquid Fund – Direct Growth	120625	ICICI/667788	liquid	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: policy_payments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.policy_payments (id, policy_id, workspace_id, account_id, payment_date, amount, period_from, period_to, status, notes, created_at) FROM stdin;
\.


--
-- Data for Name: savings_goals; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.savings_goals (id, workspace_id, member_id, goal_name, description, target_amount, target_date, status, notes, created_at, updated_at) FROM stdin;
5b28f741-9249-4d15-b549-f7b0157d646c	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Europe Family Vacation	Summer 2027 – Paris, Rome, Switzerland	350000.00	2027-05-01	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
54104dca-61c8-400b-b180-292e5932cd98	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	New Car Down Payment	Upgrade to Hyundai Creta 2027	200000.00	2027-03-01	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
b8ce6a35-f079-4674-9b67-5836a25eaa2d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	0d0a1483-fc0e-4cc8-836e-af70415cd0c7	Arjun Higher Education Fund	Corpus for MBA or MS abroad	1500000.00	2030-06-01	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
beca073f-90ca-4cbf-8492-a2c0ec077da8	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	05231b26-81cc-4b9a-b343-e75bbb888dce	Emergency Fund (6 months)	6× monthly expenses as liquid buffer	600000.00	2027-12-31	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: sips; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.sips (id, folio_id, workspace_id, account_id, amount, frequency, start_date, end_date, sip_date, status, notes, created_at, updated_at) FROM stdin;
0296e586-1351-43a2-924c-1fcb5d463166	b7b8b5af-aa8d-49d7-b62a-9b06eae224da	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	5000.00	monthly	2024-04-05	\N	5	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
a44861ea-4044-421d-ba0a-3ac578cf605e	ebe2a899-0675-4c5a-bd56-f5d7fb09340b	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	5000.00	monthly	2024-04-05	\N	5	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
83321c74-2efc-45de-8ec7-98de5660984b	85e4dfab-20db-41c7-a8ab-036f51a8e241	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	3000.00	monthly	2025-01-10	\N	10	active	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: transfers; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.transfers (id, workspace_id, from_account_id, to_account_id, amount, transfer_date, description, status, reversal_of_id, reversed_at, created_at, updated_at) FROM stdin;
73f10146-3fa3-4855-b112-c419b92fe8ed	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	40000.00	2026-07-03	Salary transfer to savings	completed	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ffef469c-e1de-4567-9c89-82ed420c2381	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	40000.00	2026-08-03	Salary transfer to savings	completed	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
fea20a8c-b153-4b1f-89e3-0f9f5485f10d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	c65d022d-9e5c-4dc4-897b-f0e9199f9601	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	40000.00	2026-09-03	Salary transfer to savings	completed	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
ad4b2cbe-5c79-4fed-9bab-dbd55838b2a1	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	3dd19e82-b682-4337-811a-056208442eee	5000.00	2026-07-01	Monthly cash withdrawal	completed	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
aae912d8-2f5f-4ae1-8aa1-0aadd589d655	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	3dd19e82-b682-4337-811a-056208442eee	5000.00	2026-10-01	Monthly cash withdrawal	completed	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
2640625d-8150-4dc3-88d4-56b9bf45c47d	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	dbf66d80-7c7c-47cc-bc58-6157432e5f48	7d4b2068-695c-4f3b-9fb7-b37167f05ef5	25000.00	2026-11-20	Priya contribution – savings	completed	\N	\N	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (id, email, password_hash, full_name, timezone, currency, is_active, created_at, updated_at, is_superadmin) FROM stdin;
ed8876a7-0096-4676-9b32-e6d6fb3bc82b	vishubaudh@gmail.com	$2b$12$fpVWqZv2SUeolAF6agoiSOAD/XMWRI23438.VX8vA7aYY9ccDFfx6	vinod	Asia/Kolkata	INR	t	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30	f
02e8611e-1c00-405d-92dd-d2f193d96fe2	dbg@e.com	$2b$12$WbGa0Gup9egJkTP01OZj7uV.296O7ilg8Wew.vMGBXKdG8yxsZuaS	X	Asia/Kolkata	INR	t	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30	f
d98daac1-b7a6-4700-8735-cedcda4f469e	dbg2@e.com	$2b$12$.HVt1wPEcR8zIjUA91kHnOxgct0m/tUugtSP3xfwTs0wOLonzcx1u	X	Asia/Kolkata	INR	t	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30	f
6e2521b1-3dc2-4e69-99d0-dea736f12567	t@t.com	$2b$12$RgQ6hHkVaHCgDUy/PRdVa.jlaSUr7xrfiBnx7sqR5KonukL9l4Qy2	T	Asia/Kolkata	INR	t	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30	f
f4c25d31-36b5-4f08-8d6a-f01bae15966b	t2@t.com	$2b$12$s335Yxu9FPUCRx8AN9cp8eeDRy2uVt1zRB1I6ZJS9Etq53DeFhiBy	T	Asia/Kolkata	INR	t	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30	f
038af333-e53f-4a73-8a56-19125baaf6bc	vinod.sharma@example.com	$2b$12$HBU/GUtLIYc0Xrrba1CUkugqMd8oJjppChv9rvQH7AR3pvfCrhe0a	Vinod Sharma	Asia/Kolkata	INR	t	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30	f
568c19bc-397e-49af-ad03-9b37cbcb2bdc	admin@moneymgmt.local	$2b$12$u7oVDUnkOafeQNoNUyqTHuWUsknpUfdE3s7l64rZvsC8Gya.yQRGu	Super Admin	Asia/Kolkata	INR	t	2026-12-04 13:38:14.066061+05:30	2026-12-04 13:38:14.066061+05:30	t
\.


--
-- Data for Name: workspace_invitations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.workspace_invitations (id, workspace_id, email, role, token, status, expires_at, created_at) FROM stdin;
\.


--
-- Data for Name: workspace_members; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.workspace_members (id, workspace_id, user_id, role, member_relation, status, created_at, updated_at) FROM stdin;
dbf6d02a-0eac-476d-8529-6f738fd4fcb1	ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	ed8876a7-0096-4676-9b32-e6d6fb3bc82b	owner	self	active	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
2a56eacb-0481-4d8f-93af-a7b5505f5925	81402729-3a8e-46fd-8602-ac90aad2da09	02e8611e-1c00-405d-92dd-d2f193d96fe2	owner	self	active	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
d2b77976-9ef8-4bd7-ba5e-e36f2a0150ee	e37ea183-fa9d-47a7-87df-75295072db38	d98daac1-b7a6-4700-8735-cedcda4f469e	owner	self	active	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
17d25e5f-ccda-42ff-982c-e4f02194825f	7c0cc2bb-ced9-44ae-bfa5-54a775635b87	6e2521b1-3dc2-4e69-99d0-dea736f12567	owner	self	active	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
c9db6fef-2cef-4299-879d-83b5eea077b0	07380379-e79c-42b8-b1cf-8661d505e105	f4c25d31-36b5-4f08-8d6a-f01bae15966b	owner	self	active	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
9d803fc2-3744-4b93-afcc-c6014a678469	1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	038af333-e53f-4a73-8a56-19125baaf6bc	owner	self	active	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Data for Name: workspaces; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.workspaces (id, name, type, owner_id, currency, timezone, created_at, updated_at) FROM stdin;
ca79bdaa-eb2b-4763-b8e2-e2aa0d18c88f	vinod's Personal	personal	ed8876a7-0096-4676-9b32-e6d6fb3bc82b	INR	Asia/Kolkata	2026-12-02 16:28:10.996128+05:30	2026-12-02 16:28:10.996128+05:30
81402729-3a8e-46fd-8602-ac90aad2da09	X's Personal	personal	02e8611e-1c00-405d-92dd-d2f193d96fe2	INR	Asia/Kolkata	2026-12-04 12:22:30.265369+05:30	2026-12-04 12:22:30.265369+05:30
e37ea183-fa9d-47a7-87df-75295072db38	X's Personal	personal	d98daac1-b7a6-4700-8735-cedcda4f469e	INR	Asia/Kolkata	2026-12-04 12:36:54.910093+05:30	2026-12-04 12:36:54.910093+05:30
7c0cc2bb-ced9-44ae-bfa5-54a775635b87	T's Personal	personal	6e2521b1-3dc2-4e69-99d0-dea736f12567	INR	Asia/Kolkata	2026-12-04 12:47:58.384344+05:30	2026-12-04 12:47:58.384344+05:30
07380379-e79c-42b8-b1cf-8661d505e105	T's Personal	personal	f4c25d31-36b5-4f08-8d6a-f01bae15966b	INR	Asia/Kolkata	2026-12-04 12:48:28.197665+05:30	2026-12-04 12:48:28.197665+05:30
1edf3d08-fa26-41ae-8b23-9d4dc05a6b3a	Sharma Family	family	038af333-e53f-4a73-8a56-19125baaf6bc	INR	Asia/Kolkata	2026-12-04 13:31:48.174625+05:30	2026-12-04 13:31:48.174625+05:30
\.


--
-- Name: account_balance_snapshots account_balance_snapshots_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.account_balance_snapshots
    ADD CONSTRAINT account_balance_snapshots_pkey PRIMARY KEY (id);


--
-- Name: accounts accounts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts
    ADD CONSTRAINT accounts_pkey PRIMARY KEY (id);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: budget_categories budget_categories_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_categories
    ADD CONSTRAINT budget_categories_pkey PRIMARY KEY (id);


--
-- Name: budgets budgets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budgets
    ADD CONSTRAINT budgets_pkey PRIMARY KEY (id);


--
-- Name: dismissed_notifications dismissed_notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dismissed_notifications
    ADD CONSTRAINT dismissed_notifications_pkey PRIMARY KEY (id);


--
-- Name: documents documents_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_pkey PRIMARY KEY (id);


--
-- Name: documents documents_stored_filename_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_stored_filename_key UNIQUE (stored_filename);


--
-- Name: expense_allocations expense_allocations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_allocations
    ADD CONSTRAINT expense_allocations_pkey PRIMARY KEY (id);


--
-- Name: expense_categories expense_categories_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_categories
    ADD CONSTRAINT expense_categories_pkey PRIMARY KEY (id);


--
-- Name: expenses expenses_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_pkey PRIMARY KEY (id);


--
-- Name: family_members family_members_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.family_members
    ADD CONSTRAINT family_members_pkey PRIMARY KEY (id);


--
-- Name: goal_contributions goal_contributions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goal_contributions
    ADD CONSTRAINT goal_contributions_pkey PRIMARY KEY (id);


--
-- Name: income_sources income_sources_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_sources
    ADD CONSTRAINT income_sources_pkey PRIMARY KEY (id);


--
-- Name: income_transactions income_transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_transactions
    ADD CONSTRAINT income_transactions_pkey PRIMARY KEY (id);


--
-- Name: insurance_policies insurance_policies_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.insurance_policies
    ADD CONSTRAINT insurance_policies_pkey PRIMARY KEY (id);


--
-- Name: investments investments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.investments
    ADD CONSTRAINT investments_pkey PRIMARY KEY (id);


--
-- Name: loan_balance_overrides loan_balance_overrides_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_balance_overrides
    ADD CONSTRAINT loan_balance_overrides_pkey PRIMARY KEY (id);


--
-- Name: loan_payments loan_payments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_payments
    ADD CONSTRAINT loan_payments_pkey PRIMARY KEY (id);


--
-- Name: loan_prepayments loan_prepayments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_prepayments
    ADD CONSTRAINT loan_prepayments_pkey PRIMARY KEY (id);


--
-- Name: loan_rate_changes loan_rate_changes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_rate_changes
    ADD CONSTRAINT loan_rate_changes_pkey PRIMARY KEY (id);


--
-- Name: loans loans_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loans
    ADD CONSTRAINT loans_pkey PRIMARY KEY (id);


--
-- Name: mf_nav_history mf_nav_history_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_nav_history
    ADD CONSTRAINT mf_nav_history_pkey PRIMARY KEY (id);


--
-- Name: mf_transactions mf_transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_transactions
    ADD CONSTRAINT mf_transactions_pkey PRIMARY KEY (id);


--
-- Name: mutual_fund_folios mutual_fund_folios_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mutual_fund_folios
    ADD CONSTRAINT mutual_fund_folios_pkey PRIMARY KEY (id);


--
-- Name: policy_payments policy_payments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.policy_payments
    ADD CONSTRAINT policy_payments_pkey PRIMARY KEY (id);


--
-- Name: savings_goals savings_goals_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.savings_goals
    ADD CONSTRAINT savings_goals_pkey PRIMARY KEY (id);


--
-- Name: sips sips_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sips
    ADD CONSTRAINT sips_pkey PRIMARY KEY (id);


--
-- Name: transfers transfers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_pkey PRIMARY KEY (id);


--
-- Name: budget_categories uq_budget_category; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_categories
    ADD CONSTRAINT uq_budget_category UNIQUE (budget_id, category_id);


--
-- Name: budgets uq_budget_period; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budgets
    ADD CONSTRAINT uq_budget_period UNIQUE (workspace_id, period_type, period_start);


--
-- Name: expense_categories uq_category_name_per_parent; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_categories
    ADD CONSTRAINT uq_category_name_per_parent UNIQUE (workspace_id, parent_id, name);


--
-- Name: dismissed_notifications uq_dismissed_notification; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dismissed_notifications
    ADD CONSTRAINT uq_dismissed_notification UNIQUE (workspace_id, user_id, alert_key);


--
-- Name: mf_nav_history uq_mf_nav_folio_date; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_nav_history
    ADD CONSTRAINT uq_mf_nav_folio_date UNIQUE (folio_id, nav_date);


--
-- Name: workspace_members uq_workspace_user; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_members
    ADD CONSTRAINT uq_workspace_user UNIQUE (workspace_id, user_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: workspace_invitations workspace_invitations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_invitations
    ADD CONSTRAINT workspace_invitations_pkey PRIMARY KEY (id);


--
-- Name: workspace_invitations workspace_invitations_token_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_invitations
    ADD CONSTRAINT workspace_invitations_token_key UNIQUE (token);


--
-- Name: workspace_members workspace_members_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_members
    ADD CONSTRAINT workspace_members_pkey PRIMARY KEY (id);


--
-- Name: workspaces workspaces_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspaces
    ADD CONSTRAINT workspaces_pkey PRIMARY KEY (id);


--
-- Name: ix_account_balance_snapshots_account_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_account_balance_snapshots_account_id ON public.account_balance_snapshots USING btree (account_id);


--
-- Name: ix_accounts_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_accounts_workspace_id ON public.accounts USING btree (workspace_id);


--
-- Name: ix_audit_logs_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_workspace_id ON public.audit_logs USING btree (workspace_id);


--
-- Name: ix_budget_categories_budget_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_budget_categories_budget_id ON public.budget_categories USING btree (budget_id);


--
-- Name: ix_budget_categories_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_budget_categories_workspace_id ON public.budget_categories USING btree (workspace_id);


--
-- Name: ix_budgets_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_budgets_workspace_id ON public.budgets USING btree (workspace_id);


--
-- Name: ix_dismissed_notifications_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_dismissed_notifications_user_id ON public.dismissed_notifications USING btree (user_id);


--
-- Name: ix_dismissed_notifications_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_dismissed_notifications_workspace_id ON public.dismissed_notifications USING btree (workspace_id);


--
-- Name: ix_documents_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_documents_workspace_id ON public.documents USING btree (workspace_id);


--
-- Name: ix_expense_allocations_expense_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_expense_allocations_expense_id ON public.expense_allocations USING btree (expense_id);


--
-- Name: ix_expense_allocations_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_expense_allocations_workspace_id ON public.expense_allocations USING btree (workspace_id);


--
-- Name: ix_expense_categories_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_expense_categories_workspace_id ON public.expense_categories USING btree (workspace_id);


--
-- Name: ix_expenses_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_expenses_workspace_id ON public.expenses USING btree (workspace_id);


--
-- Name: ix_family_members_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_family_members_workspace_id ON public.family_members USING btree (workspace_id);


--
-- Name: ix_goal_contributions_goal_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_goal_contributions_goal_id ON public.goal_contributions USING btree (goal_id);


--
-- Name: ix_income_sources_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_income_sources_workspace_id ON public.income_sources USING btree (workspace_id);


--
-- Name: ix_income_transactions_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_income_transactions_workspace_id ON public.income_transactions USING btree (workspace_id);


--
-- Name: ix_insurance_policies_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_insurance_policies_workspace_id ON public.insurance_policies USING btree (workspace_id);


--
-- Name: ix_investments_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_investments_workspace_id ON public.investments USING btree (workspace_id);


--
-- Name: ix_loan_balance_overrides_loan_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_loan_balance_overrides_loan_id ON public.loan_balance_overrides USING btree (loan_id);


--
-- Name: ix_loan_payments_loan_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_loan_payments_loan_id ON public.loan_payments USING btree (loan_id);


--
-- Name: ix_loan_prepayments_loan_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_loan_prepayments_loan_id ON public.loan_prepayments USING btree (loan_id);


--
-- Name: ix_loan_rate_changes_loan_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_loan_rate_changes_loan_id ON public.loan_rate_changes USING btree (loan_id);


--
-- Name: ix_loans_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_loans_workspace_id ON public.loans USING btree (workspace_id);


--
-- Name: ix_mf_nav_history_folio_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_mf_nav_history_folio_id ON public.mf_nav_history USING btree (folio_id);


--
-- Name: ix_mf_transactions_folio_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_mf_transactions_folio_id ON public.mf_transactions USING btree (folio_id);


--
-- Name: ix_mutual_fund_folios_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_mutual_fund_folios_workspace_id ON public.mutual_fund_folios USING btree (workspace_id);


--
-- Name: ix_policy_payments_policy_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_policy_payments_policy_id ON public.policy_payments USING btree (policy_id);


--
-- Name: ix_savings_goals_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_savings_goals_workspace_id ON public.savings_goals USING btree (workspace_id);


--
-- Name: ix_sips_folio_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_sips_folio_id ON public.sips USING btree (folio_id);


--
-- Name: ix_transfers_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_transfers_workspace_id ON public.transfers USING btree (workspace_id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_workspace_invitations_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_workspace_invitations_workspace_id ON public.workspace_invitations USING btree (workspace_id);


--
-- Name: ix_workspace_members_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_workspace_members_user_id ON public.workspace_members USING btree (user_id);


--
-- Name: ix_workspace_members_workspace_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_workspace_members_workspace_id ON public.workspace_members USING btree (workspace_id);


--
-- Name: uq_one_self_per_workspace; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_one_self_per_workspace ON public.family_members USING btree (workspace_id) WHERE ((relation)::text = 'self'::text);


--
-- Name: account_balance_snapshots account_balance_snapshots_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.account_balance_snapshots
    ADD CONSTRAINT account_balance_snapshots_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: account_balance_snapshots account_balance_snapshots_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.account_balance_snapshots
    ADD CONSTRAINT account_balance_snapshots_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: accounts accounts_owner_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts
    ADD CONSTRAINT accounts_owner_member_id_fkey FOREIGN KEY (owner_member_id) REFERENCES public.family_members(id);


--
-- Name: accounts accounts_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts
    ADD CONSTRAINT accounts_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: audit_logs audit_logs_actor_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES public.users(id);


--
-- Name: audit_logs audit_logs_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: budget_categories budget_categories_budget_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_categories
    ADD CONSTRAINT budget_categories_budget_id_fkey FOREIGN KEY (budget_id) REFERENCES public.budgets(id);


--
-- Name: budget_categories budget_categories_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_categories
    ADD CONSTRAINT budget_categories_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.expense_categories(id);


--
-- Name: budget_categories budget_categories_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_categories
    ADD CONSTRAINT budget_categories_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: budgets budgets_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budgets
    ADD CONSTRAINT budgets_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: dismissed_notifications dismissed_notifications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dismissed_notifications
    ADD CONSTRAINT dismissed_notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: dismissed_notifications dismissed_notifications_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dismissed_notifications
    ADD CONSTRAINT dismissed_notifications_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: documents documents_uploaded_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_uploaded_by_fkey FOREIGN KEY (uploaded_by) REFERENCES public.users(id);


--
-- Name: documents documents_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: expense_allocations expense_allocations_expense_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_allocations
    ADD CONSTRAINT expense_allocations_expense_id_fkey FOREIGN KEY (expense_id) REFERENCES public.expenses(id);


--
-- Name: expense_allocations expense_allocations_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_allocations
    ADD CONSTRAINT expense_allocations_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.family_members(id);


--
-- Name: expense_allocations expense_allocations_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_allocations
    ADD CONSTRAINT expense_allocations_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: expense_categories expense_categories_parent_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_categories
    ADD CONSTRAINT expense_categories_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.expense_categories(id);


--
-- Name: expense_categories expense_categories_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_categories
    ADD CONSTRAINT expense_categories_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: expenses expenses_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: expenses expenses_beneficiary_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_beneficiary_member_id_fkey FOREIGN KEY (beneficiary_member_id) REFERENCES public.family_members(id);


--
-- Name: expenses expenses_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.expense_categories(id);


--
-- Name: expenses expenses_paid_by_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_paid_by_member_id_fkey FOREIGN KEY (paid_by_member_id) REFERENCES public.family_members(id);


--
-- Name: expenses expenses_reversal_of_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_reversal_of_id_fkey FOREIGN KEY (reversal_of_id) REFERENCES public.expenses(id);


--
-- Name: expenses expenses_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: family_members family_members_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.family_members
    ADD CONSTRAINT family_members_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: family_members family_members_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.family_members
    ADD CONSTRAINT family_members_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: family_members family_members_workspace_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.family_members
    ADD CONSTRAINT family_members_workspace_member_id_fkey FOREIGN KEY (workspace_member_id) REFERENCES public.workspace_members(id);


--
-- Name: goal_contributions goal_contributions_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goal_contributions
    ADD CONSTRAINT goal_contributions_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: goal_contributions goal_contributions_goal_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goal_contributions
    ADD CONSTRAINT goal_contributions_goal_id_fkey FOREIGN KEY (goal_id) REFERENCES public.savings_goals(id);


--
-- Name: goal_contributions goal_contributions_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goal_contributions
    ADD CONSTRAINT goal_contributions_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: income_sources income_sources_default_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_sources
    ADD CONSTRAINT income_sources_default_account_id_fkey FOREIGN KEY (default_account_id) REFERENCES public.accounts(id);


--
-- Name: income_sources income_sources_received_by_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_sources
    ADD CONSTRAINT income_sources_received_by_member_id_fkey FOREIGN KEY (received_by_member_id) REFERENCES public.family_members(id);


--
-- Name: income_sources income_sources_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_sources
    ADD CONSTRAINT income_sources_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: income_transactions income_transactions_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_transactions
    ADD CONSTRAINT income_transactions_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: income_transactions income_transactions_received_by_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_transactions
    ADD CONSTRAINT income_transactions_received_by_member_id_fkey FOREIGN KEY (received_by_member_id) REFERENCES public.family_members(id);


--
-- Name: income_transactions income_transactions_reversal_of_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_transactions
    ADD CONSTRAINT income_transactions_reversal_of_id_fkey FOREIGN KEY (reversal_of_id) REFERENCES public.income_transactions(id);


--
-- Name: income_transactions income_transactions_source_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_transactions
    ADD CONSTRAINT income_transactions_source_id_fkey FOREIGN KEY (source_id) REFERENCES public.income_sources(id);


--
-- Name: income_transactions income_transactions_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_transactions
    ADD CONSTRAINT income_transactions_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: insurance_policies insurance_policies_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.insurance_policies
    ADD CONSTRAINT insurance_policies_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.family_members(id);


--
-- Name: insurance_policies insurance_policies_payment_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.insurance_policies
    ADD CONSTRAINT insurance_policies_payment_account_id_fkey FOREIGN KEY (payment_account_id) REFERENCES public.accounts(id);


--
-- Name: insurance_policies insurance_policies_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.insurance_policies
    ADD CONSTRAINT insurance_policies_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: investments investments_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.investments
    ADD CONSTRAINT investments_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.family_members(id);


--
-- Name: investments investments_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.investments
    ADD CONSTRAINT investments_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: loan_balance_overrides loan_balance_overrides_loan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_balance_overrides
    ADD CONSTRAINT loan_balance_overrides_loan_id_fkey FOREIGN KEY (loan_id) REFERENCES public.loans(id);


--
-- Name: loan_balance_overrides loan_balance_overrides_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_balance_overrides
    ADD CONSTRAINT loan_balance_overrides_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: loan_payments loan_payments_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_payments
    ADD CONSTRAINT loan_payments_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: loan_payments loan_payments_loan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_payments
    ADD CONSTRAINT loan_payments_loan_id_fkey FOREIGN KEY (loan_id) REFERENCES public.loans(id);


--
-- Name: loan_payments loan_payments_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_payments
    ADD CONSTRAINT loan_payments_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: loan_prepayments loan_prepayments_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_prepayments
    ADD CONSTRAINT loan_prepayments_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: loan_prepayments loan_prepayments_loan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_prepayments
    ADD CONSTRAINT loan_prepayments_loan_id_fkey FOREIGN KEY (loan_id) REFERENCES public.loans(id);


--
-- Name: loan_prepayments loan_prepayments_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_prepayments
    ADD CONSTRAINT loan_prepayments_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: loan_rate_changes loan_rate_changes_loan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_rate_changes
    ADD CONSTRAINT loan_rate_changes_loan_id_fkey FOREIGN KEY (loan_id) REFERENCES public.loans(id);


--
-- Name: loan_rate_changes loan_rate_changes_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loan_rate_changes
    ADD CONSTRAINT loan_rate_changes_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: loans loans_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loans
    ADD CONSTRAINT loans_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.family_members(id);


--
-- Name: loans loans_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.loans
    ADD CONSTRAINT loans_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: mf_nav_history mf_nav_history_folio_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_nav_history
    ADD CONSTRAINT mf_nav_history_folio_id_fkey FOREIGN KEY (folio_id) REFERENCES public.mutual_fund_folios(id);


--
-- Name: mf_nav_history mf_nav_history_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_nav_history
    ADD CONSTRAINT mf_nav_history_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: mf_transactions mf_transactions_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_transactions
    ADD CONSTRAINT mf_transactions_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: mf_transactions mf_transactions_folio_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_transactions
    ADD CONSTRAINT mf_transactions_folio_id_fkey FOREIGN KEY (folio_id) REFERENCES public.mutual_fund_folios(id);


--
-- Name: mf_transactions mf_transactions_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mf_transactions
    ADD CONSTRAINT mf_transactions_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: mutual_fund_folios mutual_fund_folios_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mutual_fund_folios
    ADD CONSTRAINT mutual_fund_folios_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.family_members(id);


--
-- Name: mutual_fund_folios mutual_fund_folios_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mutual_fund_folios
    ADD CONSTRAINT mutual_fund_folios_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: policy_payments policy_payments_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.policy_payments
    ADD CONSTRAINT policy_payments_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: policy_payments policy_payments_policy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.policy_payments
    ADD CONSTRAINT policy_payments_policy_id_fkey FOREIGN KEY (policy_id) REFERENCES public.insurance_policies(id);


--
-- Name: policy_payments policy_payments_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.policy_payments
    ADD CONSTRAINT policy_payments_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: savings_goals savings_goals_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.savings_goals
    ADD CONSTRAINT savings_goals_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.family_members(id);


--
-- Name: savings_goals savings_goals_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.savings_goals
    ADD CONSTRAINT savings_goals_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: sips sips_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sips
    ADD CONSTRAINT sips_account_id_fkey FOREIGN KEY (account_id) REFERENCES public.accounts(id);


--
-- Name: sips sips_folio_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sips
    ADD CONSTRAINT sips_folio_id_fkey FOREIGN KEY (folio_id) REFERENCES public.mutual_fund_folios(id);


--
-- Name: sips sips_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sips
    ADD CONSTRAINT sips_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: transfers transfers_from_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_from_account_id_fkey FOREIGN KEY (from_account_id) REFERENCES public.accounts(id);


--
-- Name: transfers transfers_reversal_of_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_reversal_of_id_fkey FOREIGN KEY (reversal_of_id) REFERENCES public.transfers(id);


--
-- Name: transfers transfers_to_account_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_to_account_id_fkey FOREIGN KEY (to_account_id) REFERENCES public.accounts(id);


--
-- Name: transfers transfers_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: workspace_invitations workspace_invitations_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_invitations
    ADD CONSTRAINT workspace_invitations_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: workspace_members workspace_members_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_members
    ADD CONSTRAINT workspace_members_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: workspace_members workspace_members_workspace_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspace_members
    ADD CONSTRAINT workspace_members_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES public.workspaces(id);


--
-- Name: workspaces workspaces_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workspaces
    ADD CONSTRAINT workspaces_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id);


--
-- PostgreSQL database dump complete
--

\unrestrict KnQj3Ve73tj5GSF2KpLlW9a2y9sCusV5Tll9nIZ5POd4WFIAEsh0ctUt5YFuWZg

