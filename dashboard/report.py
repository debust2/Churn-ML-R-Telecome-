from html import escape

from dashboard.explorer import explorer

def render(r, path, predictions):
    def table(headers, rows):
        head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>" for row in rows)
        return f"<div class='scroll'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    def chart(rows):
        limit = max(1, max(row["timely"] for row in rows))
        return "".join(f"<div class='row'><b>{row['h']} дней</b><div class='track'><i style='width:{100*row['timely']/limit:.1f}%'></i></div><strong>{row['timely']}</strong></div>" for row in rows)
    winner = r["winner"]
    chosen = next(row for row in r["test"] if row["h"] == winner)
    baseline = r["test"][0]
    diff = chosen["timely"] - baseline["timely"]
    metrics = table(["Горизонт", "Контакты", "Ушли в срок модели", "Average precision", "Доля оттока", "Медиана запаса¹"],
        [[f"{a['h']} дней", a["contacts"], f"{a['precision']:.1%}", f"{a['ap']:.3f}", f"{a['prevalence']:.1%}",
          "—" if a["median"] is None else f"{a['median']:.0f} дн."] for a in r["test"]])
    patterns = table(["Исход", "Клиенты", "Δ трафика²", "Звонки / нед.", "Мин. сбоев / нед.", "Недели с просрочкой"],
        [[p["segment"], p["n"], f"{p['traffic']:+.1%}", f"{p['calls']:.2f}", f"{p['outages']:.1f}", f"{p['late']:.1%}"] for p in r["patterns"]])
    periods = table(["Выборка", "Первый срез", "Последний срез", "Клиенто-недели"],
                    [[k, *v] for k, v in r["periods"].items()])
    path.write_text(f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Горизонт удержания · R-Telecome</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f4f6f5;color:#142e32;font:16px/1.5 'Segoe UI',sans-serif}}main,header>div{{max-width:1120px;margin:auto;padding:28px}}header{{background:#103b41;color:#f4faf4}}header small{{color:#a2e3cc;letter-spacing:.08em}}h1{{font-size:clamp(34px,6vw,67px);line-height:1.04;margin:26px 0 15px;letter-spacing:-.045em}}header p{{max-width:710px}}h2,h3{{line-height:1.2}}section,article{{background:white;border:1px solid #d5e0dc;border-radius:14px;padding:22px;margin:12px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}}article strong{{font-size:38px;display:block;color:#07695e}}article p{{margin:0}}.row{{display:grid;grid-template-columns:70px 1fr 40px;gap:12px;align-items:center;margin:15px 0}}.track{{background:#edf2f0;border-radius:4px}}i{{display:block;background:#258a79;height:14px;border-radius:4px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}td,th{{text-align:left;border-bottom:1px solid #dde6e1;padding:10px;font-size:14px}}th{{color:#46615e}}summary{{cursor:pointer;font-weight:650}}p.note{{color:#50686a;font-size:14px}}a{{color:#097369}}
    </style><header><div><small>R-TELECOME · УЧЕБНОЕ ИССЛЕДОВАНИЕ</small><h1>Горизонт удержания</h1><p>За сколько дней до отключения можно выявить абонента, пока у команды ещё есть время связаться с ним?</p><p>{escape(r['dataset'])} · {r['customers']} договоров · исходы известны по {r['cutoff']}</p></div></header><main>
    {explorer(predictions, winner)}
    <div class="grid"><article>Выбор по валидации<strong>{winner} дней</strong><p>Горизонт прогноза</p></article><article>На отложенном периоде<strong>{chosen['timely']}</strong><p>Уникальных своевременных сигналов</p></article><article>Нагрузка команды<strong>{r['capacity']} / нед.</strong><p>Лимит контактов для каждой модели</p></article></div>
    <section><h2>Сколько уходов обнаружили вовремя</h2><p>Считаем уникальных клиентов, попавших в список за {r['min_lead']}–90 дней до расторжения. Длина окна одинакова для всех моделей.</p><div class="grid"><div><h3>Валидация · выбор</h3>{chart(r['valid'])}</div><div><h3>Тест · проверка</h3>{chart(r['test'])}</div></div><p>На тесте разница выбранной модели с 30-дневной составляет <b>{diff:+d}</b> своевременных сигналов. Фактическое удержание требует отдельной проверки кампанией с контрольной группой.</p></section>
    <section><h2>Качество на тесте</h2>{metrics}<p class="note">¹ Дни от контакта до ухода среди попавших в список и ушедших за 1–90 дней. Average precision сравнивайте с долей оттока своего горизонта.</p></section>
    <section><h2>Поведение перед отключением</h2><p>Клиенты на первую дату теста, сгруппированные по дальнейшему исходу.</p>{patterns}<p class="note">² Медианное изменение среднего недельного трафика за последние четыре недели к предыдущим четырём. Остальные показатели усреднены по последним четырём неделям.</p></section>
    <section><details><summary>Данные и методика</summary><p>{r['raw']} строк активности → {r['clean']} пригодных срезов. Для каждой даты используем историю, доступную к концу недели. Три логистические регрессии прогнозируют уход в следующие 30, 60 и 90 дней.</p>{periods}<p>Между выборками оставлен запас для созревания меток. Повторный контакт разрешён спустя 90 дней. При равном числе своевременных сигналов выбирается короткий горизонт. Очередь контактов начинается пустой на каждом оценочном периоде.</p></details></section></main></html>""", encoding="utf-8")
