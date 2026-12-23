"""Synthetic checkout quote CLI. All amounts use integer minor units."""
import argparse
import json

BUILD = "checkout-rc2"


def quote(subtotal, shipping):
    if subtotal < 0 or shipping < 0:
        raise ValueError("amounts must be nonnegative")
    discount = 500 if subtotal + shipping >= 10000 else 0
    taxable = subtotal - discount
    sales_tax = (taxable + 5) // 10
    return dict(build=BUILD, subtotal=subtotal, shipping=shipping, discount=discount,
                sales_tax=sales_tax, total=taxable + shipping + sales_tax)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--subtotal", required=True, type=int)
    p.add_argument("--shipping", required=True, type=int)
    args = p.parse_args()
    try:
        print(json.dumps(quote(args.subtotal, args.shipping), sort_keys=True))
    except ValueError as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
