from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
 alter table notifications add column attempts integer not null default 0,
 add column next_attempt timestamptz default now(), add column delivered timestamptz;
 create index pending_notice on notifications(next_attempt) where delivered is null;
 create table reminders(booking int references bookings,starts timestamptz,kind text,primary key(booking,starts,kind));
 create index payment_queue on payments(status,created);
 create index booking_queue on bookings(status,expires);
 create index notice_owner on notifications(owner,id);
 create index topic_offers on tutor_interests(problem);
 create index ledger_owner on wallet_transactions(tutor);
 create table transfer_references(reference text primary key,kind text not null);
 insert into transfer_references select reference,'refund' from refunds;
 insert into transfer_references select reference,'payout' from withdrawal_requests where reference is not null;
 create function register_transfer() returns trigger language plpgsql as $$
 begin
 if new.reference is not null and (tg_op='INSERT' or new.reference is distinct from old.reference) then
 insert into transfer_references values(new.reference,tg_table_name);
 end if;
 return new;
 end$$;
 create trigger refund_ref before insert on refunds for each row execute function register_transfer();
 create trigger payout_ref before update of reference on withdrawal_requests for each row execute function register_transfer();
 """)


def downgrade():
    raise RuntimeError("Restore a verified snapshot")
