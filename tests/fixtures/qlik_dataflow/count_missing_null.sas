data work.count_input;
  infile datalines dsd dlm=',' truncover;
  length group_key $1 char_value $12;
  input row_id :8. group_key :$1. numeric_value char_value :$12.;
  datalines;
1,A,10,alpha
2,A,,
3,B,2,beta
4,B,,gamma
5,B,.A,
;
run;

proc sql;
  create table work.count_global as
  select count(*) as count_rows,
         count(numeric_value) as count_numeric,
         count(char_value) as count_character
  from work.count_input;

  create table work.count_by_group as
  select group_key,
         count(*) as count_rows,
         count(numeric_value) as count_numeric,
         count(char_value) as count_character
  from work.count_input
  group by group_key;
quit;
