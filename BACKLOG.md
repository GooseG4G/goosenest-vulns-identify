# Backlog

- Сравнить обход итераторов конфигураций и контейнеров в `workflow/tasks/services/services.py` (`services_task`) и `workflow/secrets/environment/environment.py` (`get_secret_environment`): сейчас первая функция отдельно обрабатывает результаты двух итераторов и объединяет словари, а вторая обходит список итераторов вложенными циклами. Рассмотреть единый подход, например `itertools.chain` или список итераторов.
