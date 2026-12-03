"""Read-only, conditional opportunities derived from the scanner catalog."""
from collections import defaultdict

RULES = [
    ({'payment_status'}, 'Payment status analysis', 'تحليل حالات الدفع', 'Compare counts by confirmed payment status; verify currency before summing amounts.', 'مقارنة الأعداد حسب حالة الدفع بعد التحقق منها، والتحقق من العملة قبل جمع المبالغ.'),
    ({'transaction_status'}, 'Operational outcome analysis', 'تحليل نتائج العمليات', 'Compare counts by confirmed operational status; normalize equivalent labels.', 'مقارنة أعداد العمليات حسب الحالة بعد التحقق منها وتوحيد المسميات.'),
    ({'financial_amount','transaction_amount','monetary_amount'}, 'Analyze monetary amounts', 'تحليل المبالغ المالية', 'Compare aggregate amounts after verifying currency and amount definitions.', 'مقارنة إجمالي المبالغ بعد التحقق من العملة وتعريف المبلغ.'),
    ({'duration_milliseconds','duration_minutes','duration_seconds'}, 'Measure processing time', 'قياس مدة العمليات', 'Compare aggregate processing durations after verifying units.', 'مقارنة مدد العمليات بعد التحقق من وحدات القياس.'),
    ({'country','country_code','city'}, 'Geographic distribution', 'التوزيع الجغرافي', 'Summarize counts by geography after validating labels and permitted purpose.', 'تلخيص الأعداد حسب الموقع بعد التحقق من المسميات والغرض المسموح.'),
    ({'age'}, 'Age distribution', 'التوزيع العمري', 'Use broad age bands and aggregated counts, not individual profiles.', 'استخدام فئات عمرية واسعة وأعداد مجمعة دون ملفات فردية.'),
]

def derive(report):
    fields = report.get('classifications', [])
    issues = report.get('quality', {}).get('issues', [])
    candidates = report.get('datalens_relationship_candidates', [])
    grouped = defaultdict(list)
    for f in fields: grouped[f.get('table_name')].append(f)
    def opportunity(title, title_ar, benefit, benefit_ar, required, relation=None):
        keys = {(f['table_name'], f['column_name']) for f in required}
        return dict(title=title, title_ar=title_ar, benefit=benefit, benefit_ar=benefit_ar,
                    fields=[dict(table_name=t,column_name=c) for t,c in sorted(keys)],
                    quality_issues=[i for i in issues if (i.get('table_name'),i.get('column_name')) in keys],
                    review_fields=[dict(table_name=f['table_name'],column_name=f['column_name']) for f in required if f.get('review_required') or f.get('governance_review_required')],
                    sensitive_or_uncertain=any(f.get('personal_data')!='no' or f.get('sensitivity') not in {'public','internal'} or f.get('pdpl_category','not_personal') != 'not_personal' or f.get('governance_review_required') or f.get('governance_possible_sensitive') or ('ndmo_level' in f and f['ndmo_level']!='Public') for f in required),
                    relationship=relation, status='conditional', generation_method='catalog_rules')
    out=[]
    for table, fs in grouped.items():
        for kinds,title,ta,b,ba in RULES:
            matches=[f for f in fs if f.get('semantic_type') in kinds]
            if matches: out.append(opportunity(title,ta,b,ba,matches))
    by_key={(f['table_name'],f['column_name']):f for f in fields}
    for r in candidates:
        a=by_key.get((r['source_table'],r['source_column'])); b=by_key.get((r['target_table'],r['target_column']))
        if a and b and not r.get('ambiguous_overlap') and r.get('target_unique') and r['source_table'] != r['target_table']:
            out.append(opportunity('Cross-table aggregate analysis','تحليل مجمع عبر الجداول', 'Compare record counts across related tables after validating join meaning, uniqueness and unmatched keys.', 'مقارنة أعداد السجلات عبر الجداول بعد التحقق من معنى الربط وتفرد المفاتيح والقيم غير المطابقة.',[a,b],r))
    return out
