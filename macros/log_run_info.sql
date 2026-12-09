{% macro log_run_info() %}
    {# Called via on-run-end hooks to write per-run metadata into a run log table #}
    {% set log_query %}
        insert into {{ target.database }}.audit.dbt_run_log
            (run_id, run_started_at, invocation_mode, target_name, dbt_version)
        values
            ('{{ invocation_id }}',
             '{{ run_started_at }}',
             '{{ invocation_args_dict.get("which", "unknown") }}',
             '{{ target.name }}',
             '{{ dbt_version }}')
    {% endset %}

    {% do run_query(log_query) %}
    {% do log("Run " ~ invocation_id ~ " logged to audit.dbt_run_log", info=true) %}
{% endmacro %}
