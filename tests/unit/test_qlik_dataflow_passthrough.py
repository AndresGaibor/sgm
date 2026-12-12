from sgm.qlik.dataflow.passthrough import unwrap_impala_execute


def test_create_table_as_select_is_unwrapped_without_storage_clause():
    source = (
        "proc sql;\n"
        "execute by impala (\n"
        "  create table a.b stored as parquet as\n"
        "  select x, (1 + 2) as y from c.d where z = ')'\n"
        ");\n"
        "quit;"
    )

    result = unwrap_impala_execute(source)

    assert "execute" not in result.lower()
    assert "create table a.b as" in result
    assert "select x, (1 + 2) as y from c.d where z = ')'" in result
    assert "stored" not in result.lower()
    assert result.count("\n") == source.count("\n")


def test_if_not_exists_is_dropped_and_wrapper_variants_are_accepted():
    source = (
        "execute (create table if not exists &lib..t stored as parquet as select 1 as a from w) "
        "by impala;"
    )

    assert unwrap_impala_execute(source) == "create table &lib..t as select 1 as a from w;"


def test_maintenance_statements_are_removed_and_other_statements_stay():
    source = (
        "execute (drop table if exists a.b purge) by impala;\n"
        "execute (set SYNC_DDL=1) by impala;\n"
        "execute (compute stats a.b) by impala;\n"
        "execute (insert into a.b select 1) by impala;\n"
    )

    result = unwrap_impala_execute(source)

    assert "drop" not in result.lower()
    assert "sync_ddl" not in result.lower()
    assert "compute" not in result.lower()
    assert "execute (insert into a.b select 1) by impala;" in result
    assert result.count("\n") == source.count("\n")


def test_execute_inside_comments_strings_and_macro_names_is_left_alone():
    source = (
        "/* execute (create table a stored as parquet as select 1) by impala; */\n"
        "%put 'execute (drop table x) by impala;';\n"
        "%execute (drop table x) by impala;\n"
    )

    assert unwrap_impala_execute(source) == source
