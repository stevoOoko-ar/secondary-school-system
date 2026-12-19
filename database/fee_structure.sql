-- Stage 4: term-specific fee structures, bursaries, and M-Pesa receipts.
-- Run after database/extensions.sql. Safe to re-run.

create table if not exists academic_years(
    academic_year smallint primary key check(academic_year between 2026 and 2036)
);

insert into academic_years (academic_year)
select generate_series(2026, 2036)::smallint
on conflict (academic_year) do nothing;

insert into academic_years (academic_year)
select distinct academic_year from fee_structures
on conflict (academic_year) do nothing;

alter table fee_structures
    add column if not exists term smallint not null default 1;
alter table fee_structures
    add column if not exists boarder_fee numeric(12, 2);
alter table fee_structures
    add column if not exists day_fee numeric(12, 2);

update fee_structures
set boarder_fee = amount
where boarder_fee is null;
update fee_structures
set day_fee = amount
where day_fee is null;

alter table fee_structures
    alter column boarder_fee set default 0,
    alter column boarder_fee set not null,
    alter column day_fee set default 0,
    alter column day_fee set not null;

do $$
declare fee_constraint record;
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid = 'fee_structures'::regclass
          and conname = 'fee_structures_boarder_fee_check'
    ) then
        alter table fee_structures
            add constraint fee_structures_boarder_fee_check check(boarder_fee >= 0);
    end if;

    if not exists (
        select 1 from pg_constraint
        where conrelid = 'fee_structures'::regclass
          and conname = 'fee_structures_day_fee_check'
    ) then
        alter table fee_structures
            add constraint fee_structures_day_fee_check check(day_fee >= 0);
    end if;

    for fee_constraint in
        select conname
        from pg_constraint
        where conrelid = 'fee_structures'::regclass
          and contype = 'u'
          and pg_get_constraintdef(oid) = 'UNIQUE (academic_year, name)'
    loop
        execute format('alter table fee_structures drop constraint %I', fee_constraint.conname);
    end loop;

    if not exists (
        select 1 from pg_constraint
        where conrelid = 'fee_structures'::regclass
          and conname = 'fee_structures_academic_year_term_name_key'
    ) then
        alter table fee_structures
            add constraint fee_structures_academic_year_term_name_key
            unique(academic_year, term, name);
    end if;

    if not exists (
        select 1 from pg_constraint
        where conrelid = 'fee_structures'::regclass
          and conname = 'fee_structures_term_check'
    ) then
        alter table fee_structures
            add constraint fee_structures_term_check check(term between 1 and 3);
    end if;

    if not exists (
        select 1 from pg_constraint
        where conrelid = 'fee_structures'::regclass
          and conname = 'fee_structures_academic_year_fkey'
    ) then
        alter table fee_structures
            add constraint fee_structures_academic_year_fkey
            foreign key(academic_year) references academic_years(academic_year)
            on delete restrict;
    end if;
end
$$;

alter table student_fee_assessments
    add column if not exists bursary_amount numeric(12, 2) not null default 0;
alter table student_fee_assessments
    add column if not exists sponsor_name varchar(150);
alter table student_fee_assessments
    add column if not exists bursary_type varchar(20);

alter table student_fee_assessments
    drop constraint if exists student_fee_assessments_bursary_amount_check;
alter table student_fee_assessments
    add constraint student_fee_assessments_bursary_amount_check
    check(bursary_amount >= 0 and bursary_amount <= amount_due);

alter table student_fee_assessments
    drop constraint if exists student_fee_assessments_bursary_type_check;
alter table student_fee_assessments
    add constraint student_fee_assessments_bursary_type_check
    check(bursary_type is null or bursary_type in ('Government', 'Private', 'Challenge', 'Talent'));

alter table fee_payments
    add column if not exists mpesa_receipt_number varchar(100);

do $$
declare payment_date_type text;
begin
    select data_type into payment_date_type
    from information_schema.columns
    where table_schema = current_schema()
      and table_name = 'fee_payments'
      and column_name = 'payment_date';

    if payment_date_type = 'date' then
        alter table fee_payments
            alter column payment_date type timestamptz
            using payment_date::timestamp at time zone 'UTC';
    elsif payment_date_type = 'timestamp without time zone' then
        alter table fee_payments
            alter column payment_date type timestamptz
            using payment_date at time zone 'UTC';
    end if;
end
$$;

alter table fee_payments
    alter column payment_date set default current_timestamp;

