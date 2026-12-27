from natural import root, ZipFile, pd
import openpyxl, io, sqlite3, csv


def prepare():
    with ZipFile(root / "retail.zip") as z:
        book = openpyxl.load_workbook(
            io.BytesIO(z.read("Online Retail.xlsx")), read_only=True, data_only=True
        )
        rows = book.active.values
        assert next(rows)[0] == "InvoiceNo"
        db = sqlite3.connect(":memory:")
        db.execute(
            "create table lines(invoice text, country text,period int,units int,revenue real,cancel int)"
        )

        def records():
            for inv, stock, desc, n, date, price, customer, country in rows:
                yield str(
                    inv
                ), country, date.year * 100 + date.month, n, n * price, int(
                    str(inv).upper().startswith("C")
                )

        db.executemany("insert into lines values(?,?,?,?,?,?)", records())
        assert db.execute("select count(*) from lines").fetchone()[0] == 541909
        for name, keys in [("market", "country,period,cancel"), ("months", "period")]:
            q = f"select {keys},count(*) as lines,count(distinct invoice) as orders,sum(units) as units,round(sum(revenue),4) as revenue from lines group by {keys} order by {keys}"
            pd.read_sql_query(q, db).to_csv(root / (name + ".csv"), index=False)
        print(
            db.execute(
                "select count(distinct invoice),sum(units),sum(revenue) from lines"
            ).fetchone()
        )


if __name__ == "__main__":
    prepare()
