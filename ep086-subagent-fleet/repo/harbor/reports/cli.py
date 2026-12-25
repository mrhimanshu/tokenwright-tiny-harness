import sys
from harbor.reports.monthly import monthly_report


def main(argv):
    if argv[:1] == ["monthly"]:
        month = argv[argv.index("--month") + 1]
        print(monthly_report(month))
        return 0
    print("usage: cli monthly --month YYYY-MM")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
