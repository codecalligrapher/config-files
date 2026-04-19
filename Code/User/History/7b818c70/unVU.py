from currex import Currency, USD


def convert_foreign(df):
    df = df.assign('usd_value') = 0
    df = df.assign('ttd_value') = 0
    # df['usd_value'] = df.apply(lambda x: float(Currency(x['currency'], x['value']).to(USD).amount), axis=1)
    # df['ttd_value'] = df.apply(lambda x: x.usd_value / 6.80 if x.currency != 'TTD' else x.value, axis=1)
    return df
