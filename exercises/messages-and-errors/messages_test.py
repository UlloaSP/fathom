import clingo
import pytest
from clingo import MessageCode

from messages import ProgramWarnings, capture, diagnose, limited, parse_message, strict_ground


@pytest.mark.task(taskno=1)
def test_programa_limpio():
    assert capture("a. b :- a.") == ([], None)


@pytest.mark.task(taskno=1)
def test_aviso_de_atomo_indefinido():
    messages, error = capture("a :- b.")
    assert error is None
    assert len(messages) == 1
    code, text = messages[0]
    assert code == MessageCode.AtomUndefined
    assert "atom does not occur in any rule head" in text


@pytest.mark.task(taskno=1)
def test_error_de_sintaxis_no_lanza():
    messages, error = capture("a :- b,, .")
    assert error == "parsing failed"
    assert [c for c, _ in messages] == [MessageCode.RuntimeError]
    assert "syntax error" in messages[0][1]


@pytest.mark.task(taskno=1)
def test_error_de_grounding_no_lanza():
    messages, error = capture("p(X) :- not q(X).")
    assert error == "grounding stopped because of errors"
    assert "unsafe variables" in messages[0][1]


@pytest.mark.task(taskno=1)
def test_varios_codigos_en_orden():
    messages, _ = capture("p(1+a). q :- r. #show s/1.")
    assert [c for c, _ in messages].count(MessageCode.OperationUndefined) == 1
    assert [c for c, _ in messages].count(MessageCode.AtomUndefined) == 2


@pytest.mark.task(taskno=2)
def test_parse_rango_en_una_linea():
    text = "<block>:1:6-7: info: atom does not occur in any rule head:\n  b\n"
    assert parse_message(text) == {
        "file": "<block>", "line": 1, "column": 6, "end_line": 1, "end_column": 7,
        "level": "info", "summary": "atom does not occur in any rule head", "detail": "b",
    }


@pytest.mark.task(taskno=2)
def test_parse_rango_en_varias_lineas_con_nota():
    text = ("<block>:1:1-2:13: error: unsafe variables in:\n  q(X):-[#inc_base];not r(X).\n"
            "<block>:1:3-4: note: 'X' is unsafe\n")
    r = parse_message(text)
    assert (r["line"], r["column"], r["end_line"], r["end_column"]) == (1, 1, 2, 13)
    assert r["level"] == "error"
    assert r["summary"] == "unsafe variables in"
    assert r["detail"] == "q(X):-[#inc_base];not r(X).\n<block>:1:3-4: note: 'X' is unsafe"


@pytest.mark.task(taskno=2)
def test_parse_sin_posicion():
    r = parse_message("<cmd>: error: file could not be opened:\n  missing.lp\n")
    assert r["file"] == "<cmd>"
    assert r["line"] is None and r["column"] is None and r["end_line"] is None and r["end_column"] is None
    assert r["summary"] == "file could not be opened"
    assert r["detail"] == "missing.lp"


@pytest.mark.task(taskno=2)
def test_parse_resumen_sin_detalle():
    r = parse_message('<block>:3:1-2: error: lexer error, unexpected <EOF>\n')
    assert r["summary"] == "lexer error, unexpected <EOF>"
    assert r["detail"] == ""


@pytest.mark.task(taskno=2)
def test_parse_ruta_de_windows():
    r = parse_message("C:\\work\\enc.lp:3:8-12: info: atom does not occur in any rule head:\n  r(X)\n")
    assert r["file"] == "C:\\work\\enc.lp"
    assert (r["line"], r["column"], r["end_column"]) == (3, 8, 12)


@pytest.mark.task(taskno=2)
def test_parse_mensaje_real_de_fichero(tmp_path):
    f = tmp_path / "enc.lp"
    f.write_text("p(1).\nq(X) :-\n   p(X), r(X).\n")
    msgs = []
    ctl = clingo.Control(logger=lambda c, m: msgs.append(m))
    ctl.load(str(f))
    ctl.ground()
    r = parse_message(msgs[0])
    assert r["file"] == str(f)
    assert r["line"] == 3
    assert r["detail"] == "r(X)"


@pytest.mark.task(taskno=3)
def test_diagnose_ok_con_avisos():
    d = diagnose("a :- b. p(1+a).")
    assert d["stage"] == "ok"
    assert d["errors"] == []
    assert sorted(w["code"] for w in d["warnings"]) == ["AtomUndefined", "OperationUndefined"]
    assert all(w["level"] == "info" for w in d["warnings"])


@pytest.mark.task(taskno=3)
def test_diagnose_fase_de_parseo():
    d = diagnose("a :- b,, .\nc :- .. .")
    assert d["stage"] == "parse"
    assert [e["line"] for e in d["errors"]] == [1, 2]
    assert all(e["code"] == "RuntimeError" and e["level"] == "error" for e in d["errors"])


@pytest.mark.task(taskno=3)
def test_diagnose_fase_de_grounding():
    d = diagnose("p(1).\nq(X) :- not r(X).")
    assert d["stage"] == "ground"
    assert d["errors"][0]["summary"] == "unsafe variables in"
    assert d["errors"][0]["line"] == 2


@pytest.mark.task(taskno=3)
def test_diagnose_include_duplicado_es_warning(tmp_path):
    inc = tmp_path / "inc.lp"
    inc.write_text("x.\n")
    path = str(inc).replace("\\", "/")
    d = diagnose(f'#include "{path}". #include "{path}".')
    assert d["stage"] == "ok"
    assert [w["code"] for w in d["warnings"]] == ["FileIncluded"]
    assert d["warnings"][0]["level"] == "warning"


@pytest.mark.task(taskno=4)
def test_strict_programa_limpio_devuelve_control():
    ctl = strict_ground("{a}. b :- a.")
    assert isinstance(ctl, clingo.Control)
    models = []
    ctl.configuration.solve.models = 0
    ctl.solve(on_model=lambda m: models.append(1))
    assert len(models) == 2


@pytest.mark.task(taskno=4)
def test_strict_lanza_con_avisos():
    with pytest.raises(ProgramWarnings) as info:
        strict_ground("a :- b. p(1+a).")
    assert info.value.codes == {MessageCode.AtomUndefined, MessageCode.OperationUndefined}
    assert len(info.value.messages) == 2


@pytest.mark.task(taskno=4)
def test_strict_respeta_permitidos():
    strict_ground("a :- b.", allowed={MessageCode.AtomUndefined})
    with pytest.raises(ProgramWarnings) as info:
        strict_ground("a :- b. p(1+a).", allowed=[MessageCode.AtomUndefined])
    assert info.value.codes == {MessageCode.OperationUndefined}


@pytest.mark.task(taskno=4)
def test_strict_los_errores_siguen_siendo_runtimeerror():
    with pytest.raises(RuntimeError) as exc:
        strict_ground("p(X) :- not q(X).")
    # NotImplementedError hereda de RuntimeError: sin esta comprobación,
    # la plantilla sin tocar pasaría el test.
    assert not isinstance(exc.value, NotImplementedError)


@pytest.mark.task(taskno=5)
def test_limite_corta_los_avisos_en_silencio():
    assert limited("a :- b. c :- d. e :- f.", 2) == (["AtomUndefined", "AtomUndefined"], None)
    assert limited("a :- b. c :- d. e :- f.", 0) == ([], None)


@pytest.mark.task(taskno=5)
def test_limite_con_errores_aborta():
    codes, error = limited("a :- b,, . c :- .. . d :- ,,.", 1)
    assert codes == ["RuntimeError"]
    assert error == "too many messages."


@pytest.mark.task(taskno=5)
def test_dentro_del_limite_el_error_normal():
    codes, error = limited("a :- b,, . c :- .. . d :- ,,.", 20)
    assert codes == ["RuntimeError"] * 3
    assert error == "parsing failed"
