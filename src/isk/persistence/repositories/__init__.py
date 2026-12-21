"""Repositories: zetten ORM-objecten om naar domeinobjecten en terug (ADR-002).

De aanroeper (servicelaag) beheert de transactie; repositories doen alleen `flush`.
"""
