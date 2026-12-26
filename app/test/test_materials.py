from app.services.material_rules import extension_of, safe_file_name, visible_to, would_cycle


def test_file_names():
    assert safe_file_name("../../etc/passwd") == "passwd"
    assert safe_file_name("C:\\dir\\book.pdf") == "book.pdf"
    assert safe_file_name("a<b>.pdf") == "ab.pdf"
    assert safe_file_name("...") == "file"
    assert extension_of("Book.PDF") == "pdf"
    assert extension_of("noext") == ""


def test_visibility():
    assert not visible_to("staff", set(), {1})
    assert visible_to("all", set(), {1})
    assert not visible_to("all", set(), set())  # родитель без подтверждённых детей
    assert visible_to("selected", {2, 3}, {3})
    assert not visible_to("selected", {2}, {3})


def test_cycle():
    parents = {1: None, 2: 1, 3: 2}
    assert would_cycle(1, 3, parents)
    assert would_cycle(2, 2, parents)
    assert not would_cycle(3, 1, parents)
    assert not would_cycle(3, None, parents)


if __name__ == "__main__":
    test_file_names()
    test_visibility()
    test_cycle()
    print("ok")
