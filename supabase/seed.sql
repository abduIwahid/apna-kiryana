-- Seed data generated from data/catalog.json + data/customers.json
-- Run after schema.sql in the Supabase SQL editor.

insert into public.items (sku,name,aliases,unit,price,bulk_threshold,bulk_price,stock,category) values ('RICE-01','Super Kernel Basmati Rice',array['chawal','basmati','super kernel','rice'],'kg',320,null,null,45,'rice') on conflict (sku) do nothing;
insert into public.items (sku,name,aliases,unit,price,bulk_threshold,bulk_price,stock,category) values ('RICE-02','Sella Rice',array['chawal','sella','rice'],'kg',270,null,null,30,'rice') on conflict (sku) do nothing;
insert into public.items (sku,name,aliases,unit,price,bulk_threshold,bulk_price,stock,category) values ('MILK-01','Olper''s Milk (1L Pack)',array['doodh','olpers','olper','milk'],'pack',290,null,null,0,'milk') on conflict (sku) do nothing;
insert into public.items (sku,name,aliases,unit,price,bulk_threshold,bulk_price,stock,category) values ('MILK-02','Tarang Tea Whitener (1L)',array['doodh','tarang','milk'],'pack',270,null,null,24,'milk') on conflict (sku) do nothing;
insert into public.items (sku,name,aliases,unit,price,bulk_threshold,bulk_price,stock,category) values ('EGG-01','Farm Fresh Eggs',array['anday','anda','egg','eggs'],'dozen',360,null,null,15,'eggs') on conflict (sku) do nothing;
insert into public.items (sku,name,aliases,unit,price,bulk_threshold,bulk_price,stock,category) values ('SUG-01','White Refined Sugar',array['cheeni','chini','sugar'],'kg',155,null,null,120,'sugar') on conflict (sku) do nothing;

insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-300-5550192','Tariq Mahmood','household',5000,1200,'["RICE-01", "MILK-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-321-4567823','Muhammad Imran','household',5000,0,'["SUG-01", "EGG-01", "MILK-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-333-9871234','Fatima Noor','household',3000,850,'["RICE-02", "MILK-02"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-300-7654321','Haji Abdul Rasheed','household',8000,2400,'["RICE-01", "SUG-01", "EGG-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-345-1122334','Shazia Bibi','household',4000,0,'["MILK-01", "EGG-01", "SUG-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-312-6677889','Bilal Ahmed','household',6000,1750,'["RICE-01", "MILK-01", "EGG-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-301-2233445','Ustad Rahim Din','dhaba',40000,18500,'["SUG-01", "RICE-02", "EGG-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-322-3344556','Naveed Akhtar','hotel',60000,27000,'["RICE-01", "MILK-01", "EGG-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-333-5566778','Ghulam Abbas','bakery',25000,9200,'["EGG-01", "MILK-02", "SUG-01"]','[]') on conflict (phone) do nothing;
insert into public.customers (phone,name,type,credit_limit,credit_balance,usual,history) values ('+92-300-9988776','Seth Muhammad Aslam','wholesale',150000,64000,'["RICE-01", "SUG-01", "MILK-01", "EGG-01"]','[]') on conflict (phone) do nothing;
