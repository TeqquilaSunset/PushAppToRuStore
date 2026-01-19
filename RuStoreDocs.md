Получение токена авторизации
Общие сведения
Метод позволяет сгенерировать JWE-токен с помощью приватного ключа, полученного в системе RuStore Консоль. Также метод проводит проверку активности владельца приложения.

подсказка
Для успешного выполнения запроса сгенерируйте приватный ключ.

Параметры взаимодействия
POST

https://public-api.rustore.ru/public/auth/

Атрибут	Тип	Обязательность	Расположение	Описание	Пример
̶c̶o̶m̶p̶a̶n̶y̶I̶d̶
Устарело	̶s̶t̶r̶i̶n̶g̶	̶Д̶а̶,̶ ̶е̶с̶л̶и̶ ̶н̶е̶ ̶у̶к̶а̶з̶а̶н̶ ̶k̶e̶y̶I̶d̶	̶b̶o̶d̶y̶	̶i̶d̶ ̶к̶о̶м̶п̶а̶н̶и̶и̶	̶1̶2̶3̶
keyId	string	Да	body	id ключа	
timestamp	string	Да	body	Время отправки запроса. Не должно отличаться от текущего серверного времени более, чем на 60 секунд.	2022-07-08T13:24:41.8328711+03:00
signature	string	Да	body	RSA-подпись SHA-512 hash от строки, содержащей timestamp запроса.
Алгоритм создания и проверки подписи: SHA512withRSA.

Необходимые действия для формирования signature:

1. Cоздаём сообщение для подписи, конкатенируя идентификатор ключа keyId и текущую дату timestamp.

Пример:
• keyId: 123
•timestamp: 2024-06-18T11:49:08.290+03:00
• Получившееся сообщение (итог конкатенации): 1232024-06-18T11:49:08.290+03:00

2. Вычисляем хэш сообщения из п.1 с использованием алгоритма SHA-512, получаем 9d864a0…………3d757f.

3. Полученный в RuStore Консоль приватный ключ, который представлен в формате Base64 декодируем, чтобы получить приватный ключ RSA. Используем его для создания цифровой подписи хэша из п.2.

4. Кодируем подпись из п.3 в Base64 для получения signature, получившийся итог AkLM0pQM……….xw== и есть параметр signature.	N/A
Пример получения токена авторизации
Python
Java
import sys
import base64
import datetime
import json
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA512

def generate_signature(key_id, private_key_content):
    private_key = RSA.import_key(base64.b64decode(private_key_content))

    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds')
    message_to_sign = key_id + timestamp
    print("Message to sign:", message_to_sign)

    hash_obj = SHA512.new(message_to_sign.encode())
    signer = pkcs1_15.new(private_key)
    signature_bytes = signer.sign(hash_obj)
    signature_value = base64.b64encode(signature_bytes).decode()

    return json.dumps({
        "keyId": key_id,
        "timestamp": timestamp,
        "signature": signature_value
    }, indent=2)

def main():
    if len(sys.argv) < 3:
        print("Обязательные параметры: keyId - id ключа, privateKey - приватный ключ\nПример: python ruStoreTokenGenerator.py 354751 MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQClnpt+5Ndcz/GBz5cXL0Z5u/nowqXWv+KwyQijSLClgar/r1jy2bnTAnvBssTOqQN...")
    else:
        key_id = sys.argv[1]
        private_key_content = sys.argv[2]
        print(generate_signature(key_id, private_key_content))

if __name__ == "__main__":
    main()



В случае проблем с пониманием алгоритма генерации параметра signature используйте .jar файл для генерации данного параметра.

Передайте ID ключа и полученный приватный ключ. В ответ вы получите тело для запроса POST /public/auth/ с параметрами keyId, timestamp и signature.

подсказка
Сформированный параметр параметра signature действует 1 минуту, так как напрямую зависит от timestamp.

Параметры ответа
Атрибут	Тип	Обязателен	Описание	Пример
code	string	Да	Код ответа.	error/OK
message	string	Нет	Расшифровка кода ответа, в случае ошибки.	Range timestamp not valid
body{}	object	Да	N/A	N/A
timestamp	timestamptz	Да	Время ответа.	2022-07-08T13:24:41.8328711+03:00
body{}
Атрибут	Тип	Обязателен	Описание	Пример
jwe	string	Да	Токен доступа к RuStore API (содержимое payload ниже). Многоразового использования.	eyJjdHkiOiJK…sv16aBl8tTg.VkWuTw
ttl	number	Да	Срок жизни токена в секундах. Срок жизни составляет 900 секунд.	900
Возможные ошибки
code	message	Описание	Возможные действия
400	Range timestamp not valid	Параметр timestamp отличается более чем на 60 секунд.	Обновите timestamp и signature
400	Signature encode error	Параметр signature сгенерирован некорректно	Необходимо заново сгенерировать параметр signature.
400	KeyId must not be null, please use this parameter for token generation	Обязательно использование одного из параметров keyId.	Проверьте, что указан параметр keyId.
Пример запроса
curl --location 'https://public-api.rustore.ru/public/auth' \
--header 'Content-Type: application/json' \
--data '{
  "keyId":"1275328",
  "timestamp":"2023-08-11T13:31:17.580+03:00",
  "signature":"U4kh.......nFkbuw=="
}

Пример успешного ответа
{
    "code": "OK",
    "message": null,
    "body": {
        "jwe": "eyJlbmMiOiJBM......nuuM227D_O1A",
        "ttl": 900
    },
    "timestamp": "2023-08-11T13:31:17.580+03:00"
}

«Получение списка приложений

Метод позволяет получить приложения, доступные владельцу аккаунта, в котором создается приватный ключ.

Параметры взаимодействия

GET

https://public-api.rustore.ru/public/v1/application

АтрибутТипОбязателенРасположениеОписаниеПримерPublic-TokenstringДаheaderТокен доступа к Public API Rustore

paginationbool

• Нет

• Да, если используете continuationToken и pageSizepathФлаг включения пагинации.

По умолчанию false.

Если необходимо настроить пагинацию, измените на true

continuationTokenstringНетpathЕсли список приложений продолжается на другой странице, API включает в ответ элемент continuationToken. Используйте значение, полученное в результате выполнения предыдущего запросаNzk0MjQ3MzcwpageSizestring

• Нет

• Да, если pagination — truepathКоличество приложений на одной страницеПо умолчанию: 20

Минимум: 1

Максимум: 1000appNamestringНетpathПараметр для поиска по appNameNameappPackagestringНетpathПараметр для поиска по package_namecom.myapp.exampleorderFieldsstringНетpathПараметр для сортировкиДоступные значения:

• appId — id приложения

• appName — наименование приложения

• appStatus — статус приложения

• appVerUpdatedAt — дата обновления версииsortDirectionsstring

• Нет

• Да, если указан параметр orderFieldspathВозможности сортировкиДоступные значения:

• ASC

• DESC

Параметры ответа

АтрибутТипОбязательностьОписаниеПримерcodestringДаКод ответаerror/OKmessagestringНетРасшифровка кода ответа

body{}objectДа


timestamptimestamptzДаВремя ответа2022-07-08T13:24:41.8328711+03:00

body{}

АтрибутТипОбязательностьОписаниеПримерcontent[]massiveДаМассив, содержащий список доступных приложений

pageSizestringДаРазмер страницыКоличество приложений для текущей пагинацииcontinuationTokenstringНетЕсли список приложений продолжается на другой странице, API включает в ответ элемент continuationTokenNzk0MjQ3Mzcw

body.content[]

АтрибутТипОбязательностьОписаниеПримерactivePricenumberНетЦена120appIdnumberДаИдентификатор приложения478564appNamestringДаНазвание приложенияПриложение1appStatusstringНетСтатус приложенияВозможные знaчения:

• ACTIVE – текущая опубликованная версия ;

• PARTIAL_ACTIVE – версия опубликована на заданный процент пользователей;

• READY_FOR_PUBLICATION – версия одобрена модератором;

• PUBLISHED – версия опубликована;

• PREVIOUS_ACTIVE – предыдущая активная версия;

• ARCHIVED – версия находится в архиве;

• REJECTED_BY_MODERATOR – версия отклонена модератором;

• TAKEN_FOR_MODERATION – версия находится на модерации;

• MODERATION – версия ожидает действий от модератора;

• AUTO_CHECK – автоматическая проверка антивирусом Касперского;

• AUTO_CHECK_FAILED – автоматическая проверка не пропустила APK;

• NOT_PUBLISHED – версия не опубликована;

• DRAFT – черновик версии;

• DELETED_DRAFT – черновик удалён;

• REJECTED_BY_SECURITY – версия отклонена со стороны ИБappVerUpdatedAttimestamptzНетДата обновления версии2024-03-11T12:23:55.596998+03:00companyNamestringДаНазвание компанииКомпания примерdeviceTypestringНетТип устройстваMOBILEiconUrlstringНетСсылка на иконку приложенияСсылка на иконкуpackageNamestringДаНаименование пакета приложенияcom.myapp.examplepaidboolНетПлатное или нетtrue/falseshortDescriptionstringНетКраткое описаниеКраткое описание приложенияversionCodenumberНетКод версии1versionNamestringНетНазвание версии1.0

Возможные ошибки

codemessageОписаниеДействия400pageSize must be not null in range [1,1000]Неправильно указано значение pageSizeПроверьте, что вы верно указали значение параметра pageSize400Invalid request contentВведены неверные данные параметровПроверьте, что вы верно указали значения параметров400if one of orderFields sortDirections is not null other param should be also not nullНе хватает данных по сортировкеПараметры orderFields и sortDirections должны указываться вместе

Пример запроса

сurl --location 'https://public-api.rustore.ru/public/v1/application' \

--header 'Content-Type: application/json' \

--header 'Public-Token: {YOURtoken}'


Пример ответа

{

"code": "OK",

"message": "OK",

"body": {

"content": [

{

"appId": 478564,

"packageName": "com.example.myapplicativfsdvf",

"appName": "компания пример",

"iconUrl": "https://platform-s3.dev.rustore.devmail.ru/rustore-public-dev1/apk/478564/content/ICON/f6b95c5f-6c45-4359-988e-a9fd759c9416.jpg",

"appStatus": "PUBLISHED",

"versionName": "1.0",

"versionCode": 1,

"companyName": "companyName",

"shortDescription": "Краткое описание",

"appVerUpdatedAt": "2024-03-11T12:23:55.596998+03:00",

"activePrice": 0,

"paid": false,

"deviceType": "MOBILE"

}

],

"continuationToken": "TlRFeE56VXcuLi4u"

},

"timestamp": "2024-09-04T13:38:39.906714473+03:00"

}», «Создание черновика версии

Метод позволяет создать черновик версии и заполнить его основной информацией.

Ограничения:

для одного приложения можно создать только один черновик. Попытка создания нескольких черновиков вызовет ошибку;

черновики, отправленные по API, не отображаются в веб-версии консоли разработчика. Они станут доступны после отправки APK на модерацию и при изменении статуса версии приложения;

создание черновика возможно только при наличии активной версии приложения;

отсутствующие данные в полях черновика будут взяты из активной версии приложения;

черновик должен соответствовать типу приложения — бесплатное или платное. В случае отправки платной версии для бесплатного приложения черновик будет обрабатываться как бесплатный;

для каждого типа версии приложения (appType) есть соответствующие категории версии. В случае несоответствия категории, при попытке загрузки приложения будет показана ошибка;

частичная публикация приложения возможна только при автоматическом (INSTANTLY) или ручном (MANUAL) типе публикации (параметр — publishType).

Параметры взаимодействия

POST

https://public-api.rustore.ru/public/v1/application/{packageName}/version

АтрибутТипОбязателенРасположениеОписаниеПримерPublic-TokenstringДаheaderТокен доступа к Public API RustoreN/ApackageNamestringДаpathНаименование пакета приложенияcom.myapp.exampleappNamestringНетbodyНаименование версии приложения.

Максимальная длина — 5 символовМоё приложениеappTypestringНетbodyТип версии приложения


Возможные значения:

• GAMES — для игр;

• MAIN — для неигровых приложений.

Передаваемые категории должны быть уникальными в рамках одного запросаGAMEScategoriesstringНетbodyКатегории версии.

Максимальное количество категорий — 2 категории"health", "news"ageLegalstringНетbodyВозрастная категория

Возможные варианты:

• 18+;

• 16+;

• 12+;

• 6+;

• 0+6+shortDescriptionstringНетbodyКраткое описание версии.

Максимальная длина — 80 символовN/Afaq

(Новый атрибут)arrayНетbodyСписок часто задаваемых вопросов и ответов для карточки приложения.

Максимум 10 элементов;

question ≤ 120 символов;

answer ≤ 500 символов;См. примерfullDescriptionstringНетbodyПолное описание версии.

Максимальная длина — 4 000 символовN/AwhatsNewstringНетbodyОписание «Что нового».

Максимальная длина — 5000 символовN/AmoderInfostringНетbodyКомментарий разработчика для модератора.

Максимальная длина — 180 символовN/ApriceValuestringНетbodyСтоимость приложения в минимальных единицах валюты (в копейках), например: «87.99 руб.» = 8799.

Значение должно быть >08799seoTagIds

arrayНетbodyID поисковых тегов из списка. Выбирайте теги согласно указанному appType. Все теги должны быть либо только для GAMES, либо только для MAIN.


Максимальное количество — 5


Важно! Значение seoTagIds не подтягивается из предыдущих версий приложения.[100, 102]publishType

stringНетbodyТип публикации.


Может принимать значения:

• MANUAL — ручная публикация;

• INSTANTLY — автоматическая публикация, сразу после прохождения модерации;

• DELAYED — отложенная публикация.

Примечание: если параметр не указан, по умолчанию он принимается за INSTANTLYMANUALpublishDateTime

timestamptz• Нет

• Да, если publishType = DELAYEDbodyДата и время для отложенной публикации.

формат: yyyy-MM-dd'T'HH:mm:ssXXX.

Указанная дата должна быть не раньше 24 часов и не позже 60 дней с планируемой даты отправки на модерацию. В дальнейшем дату отложенной публикации можно будет поменять.

Примечание: если publishType указан MANUAL или INSTANTLY, данный параметр может быть любым и не будет учитываться2022-07-08T13:24:41.8328711+03:00partialValue

numberНетbodyПроцент для частичной публикации приложения.

Может принимать значения:

• 5%;

• 10%;

• 25%;

• 50%;

• 75%

• 100%5minAndroidVersion

NewnumberДаbodyМинимальная версия Android.

Числовое поле от 1 до 168developerContacts

NewarrayНетbodyКонтакты разработчика. Массив полей:

• email — обязательное текстовое поле в формате @.* (например test@mail.ru);

• website — необязательное текстовое поле (например https://www.rustore.ru/);

• vkCommunity — необязательное текстовое поле в формате https://vk.com/* (например https://vk.com/rustore_official)См. пример

Параметры ответа

АтрибутТипОбязателенОписаниеПримерcodestringДаКод ответа.error/OKmessagestringНетРасшифровка кода ответа.N/AtimestamptimestamptzДаВремя ответа.2022-07-08T13:24:41.8328711+03:00content{}objectДаN/AN/A

content{}

АтрибутТипОбязателенРасположениеОписаниеПримерversionIdnumberДаbodyВерсия приложения.243242

Пример запроса

curl --location --request POST 'https://public-api.rustore.ru/public/v1/application/com.package.com/version' \

--header 'Content-Type: application/json' \

--header 'Public-Token: {YOURtoken}' \

--data-raw '{

"appName": "Приложение для RuStore",

"appType": "MAIN",

"categories":

[

"news",

"education"

],

"ageLegal": "7+",

"shortDescription": "Приложение для RuStore",

"fullDescription": "fullDescription - Приложение для RuStore",

"whatsNew": "whatsNew - Приложение для RuStore",

"moderInfo": "moderInfo - Приложение для RuStore",

"priceValue": 1100

"seoTagIds": [100, 102],

"faq": [

{

"question": "Как быстро проходит модерация приложения?",

"answer": "Обычно до 3 рабочих дней. Статус виден в Консоли."

},

{

"question": "Нужно ли регистрировать аккаунт для входа?",

"answer": "Да, используйте VK ID. Гостьевой режим ограничен."

}

]

}'


Пример ответа

{

"code": "OK",

"message": null,

"body": 243242,

"timestamp": "2023-07-27T10:28:59.039649+03:00"

}», «Загрузка APK-файла

Метод позволяет загрузить файл с расширением .apk для публикации.

APK-файл для версии можно обновлять.

Ограничения:

файл только с расширением .apk;

размер файла — не более 5 Гб;

загружаемая версия APK должна быть выше, чем текущая активная.

Можно загрузить сразу два APK-файла:

с разными подписями разработчика — чтобы исключить ошибки обновления у пользователей. При скачивании на витрине RuStore отдаст файл с аналогичной подписью для каждого пользователя отдельно.

с поддержкой разных сервисов (Huawei Mobile Services и Google Mobile Services) — чтобы RuStore отдал на скачивание пользователю APK-файл, который включает сервисы адаптированные под его устройство.

при загрузке нескольких файлов обязательно укажите в каком из них Huawei Mobile Services и какой файл будет доступен всем пользователям по умолчанию. Загрузить можно не более 10 файлов.

примечание

В рамках обновления 20 июля 2023 года был добавлен обязательный параметр IsMainApk в метод ниже. Также рекомендуется обновить пайплайны.

Параметры взаимодействия

POST

https://public-api.rustore.ru/public/v1/application/{packageName}/version/{versionId}/apk?isMainApk={isMainApk}&servicesType={servicesType}

АтрибутТипОбязателенРасположениеОписаниеPublic-TokenstringДаheaderТокен доступа к Public API RustorepackageNamestringДаpathИмя пакета приложенияversionIdnumberДаpathВерсия приложенияservicesType

(Новый атрибут)stringНетqueryТип сервиса, используемый в приложении. Возможные варианты:

• HMS — для APK-файлов c Huawei Mobile Servises;

• Unknown устанавливается по умолчанию, если поле не заполненоisMainApk

(Новый атрибут)booleanДаqueryПризнак, который присваивается основному APK-файлу. Значения:

• true — основной APK-файл;

• false — по умолчанию.

Form data

АтрибутТипОбязателенРасположениеОписаниеfilemultipartДаN/AФайл в виде двоичного кода

Параметры ответа

АтрибутТипОбязателенОписаниеПримерcodestringДаКод ответаerror/OKmessagestringНетРасшифровка кода ответаДетализация ошибки. Возможные варианты:

• Уже загружено максимальное количество APK-файлов / Maximum number of apk files is already uploaded;

• Уже загружен основной apk-файл / Main apk file is already uploaded;

• Уже загружен HMS APK-файл / APK file with the Huawei Mobile Services is already uploaded;

• Файл с Huawei Mobile Services не может быть основным / APK file with the Huawei Mobile Services can not be main file;

• Вы загрузили APK-файл c другим кодом-версии / APK file has different version code than the one previously uploaded;

• Код версии должен быть выше, чем загруженный ранее / The code of this version must be larger than that of the previous one;

• Версия не совпадает с предыдущей / The package does not match the previous version;

• Версия с таким именем уже существует / A package with this name already exists. Rename the package.timestamptimestamptzДаВремя ответа2022-07-08T13:24:41.8328711+03:00

Пример запроса

curl --location --request POST 'https://public-api.rustore.ru/public/v1/application/com.package.example/version/123/apk?servicesType=Unknown&isMainApk=true' \

--header 'Public-Token: {YOURtoken}' \

--form 'file=@"/Users/User/Downloads/package.apk"'», «Изменение настроек публикации

Метод позволяет изменить тип публикации, дату отложенной публикации и % для частичной публикации версии.

Ограничения:

значение % для частичной публикации возможно редактировать только в большую сторону;

если partialValue — 100, приложение считается полностью опубликованным;

можно менять или параметр partialValue, или publishType и publishDateTime (для отложенной публикации).

Параметры взаимодействия

POST

https://public-api.rustore.ru/public/v1/application/{packageName}/version/{versionId}/publish-settings

АтрибутТипОбязательностьРасположениеОписаниеПримерPublic-TokenstringДаheaderТокен доступа к Public API Rustore.N/ApackageNamestringДаpathИмя пакета приложения.N/AversionIdnumberДаpathВерсия приложения.N/ApublishTypestringНетbodyТип публикации.

Может принимать значения:

• MANUAL — ручная публикация;

• INSTANTLY — автоматическая публикация сразу после прохождения модерации;

• DELAYED — отложенная публикации.MANUALpublishDateTimetimestamptz• Нет

• Да, если publishType = DELAYEDbodyДата и время для отложенной публикации.

формат: yyyy-MM-dd'T'HH:mm:ssXXX.

Указанная дата должна быть не раньше 24 часов и не позже 60 дней с планируемой даты отправки на модерацию. В дальнейшем дату отложенной публикации можно будет поменять.

Примечание: если publishType указан MANUAL или INSTANTLY, данный параметр может быть любым и не будет учитываться.2022-07-08T13:24:41.8328711+03:00partialValuenumberНетbodyПроцент для частичной публикации приложения

Может принимать значения:

- 5%

- 10%

- 25%

- 50%

- 75%

- 100%5

Параметры ответа

АтрибутТипОбязательностьОписаниеПримерcodestringДаКод ответа.error/OKmessagestringНетРасшифровка кода ответа.N/AtimestamptimestamptzДаВремя ответа.2022-07-08T13:24:41.8328711+03:00

Пример для изменения % для частичной раскатки

curl --location 'https://public-api.rustore.ru/public/v1/application/com.example.pblsh_v2/version/704372/publish-settings' \

--header 'accept: application/json' \

--header 'Content-Type: application/json' \

--header 'Public-Token: {YOURtoken}\

--data '{

"partialValue": 100

}'


Пример ответа

{

"code": "OK",

"message": null,

"body": null,

"timestamp": "2023-08-14T15:35:12.701709488+03:00"

}», «Получение статуса версий приложений

Метод позволяет получить базовую информацию по версии, а также проверить статус версиий с возможностью фильтрации по одному или нескольким статусам.

Ограничения:

по умолчанию на каждой странице отображается по 20 версий, вы можете отображать до 100 версий на странице, указав значение в параметре size;

совместно использовать параметры пагинации и фильтрации по 1 версии — нельзя (либо пагинация с указанием пары параметров page и size либо ids).

Параметры взаимодействия

GET

https://public-api.rustore.ru/public/v1/application/{packageName}/version?ids=704095&page=0&size=2

АтрибутТипОбязательностьРасположениеОписаниеПримерPublic-TokenstringДаheaderТокен доступа к Public API Rustore.N/ApackageNamestringДаpathИмя пакета приложения.com.myapp.exampleidsnumberНетqueryid конкретной версии.


Задается при необходимости получить конкретную версию.743103NewversionStatusesstringНетqueryСписок статусов версий для фильтрации, переданные через запятую.


Если параметр не указан, выводятся версии во всех статусах.ACTIVE,DRAFTNewfilterTestingTypestringНетqueryТип версии приложения.Возможные знaчения:

•ALL – выводятся все версии со значением release и alpha;

•RELEАSE – значение по умолчанию, выводятся только опубликованные на пользователей версии;

• ALPHA – выводятся только публикуемые в качестве альфа-тестирования версии.pagenumberНетqueryНомер страницы.

Начинается с 0.0sizenumberНетqueryКоличество версий на странице.

• По умолчанию — 20.

• Максимально — 100.100

Возможные значения статусов версий

ACTIVE: Опубликована и доступна пользователям.

PARTIAL_ACTIVE: Опубликована для части пользователей (поэтапное развертывание).

READY_FOR_PUBLICATION: Одобрена модерацией, ожидает публикации (ручной или отложенной).

PREVIOUS_ACTIVE: Предыдущая опубликованная версия приложения.

ARCHIVED: Перемещена в архив разработчиком, недоступна пользователям.

REJECTED_BY_MODERATOR: Отклонена модератором по результатам проверки.

TAKEN_FOR_MODERATION: Принята на модерацию, находится в очереди или на начальном этапе проверки.

MODERATION: Находится на активном рассмотрении модератора.

AUTO_CHECK: Проходит автоматическую проверку.

AUTO_CHECK_FAILED: Автоматическая проверка не пройдена.

DRAFT: Черновик версии, не отправленный на модерацию.

DELETED_DRAFT: Удаленный черновик версии.

REJECTED_BY_SECURITY: Отклонена службой безопасности.

Параметры ответа

АтрибутТипОбязательностьОписаниеПримерcodestringДаКод ответа.error/OKmessagestringНетРасшифровка кода ответа.N/AtimestamptimestamptzДаВремя ответа.2022-07-08T13:24:41.8328711+03:00body{}objectДаN/AN/A

body{}

АтрибутТипОбязательностьОписаниеПримерcontent[]massiveДаМассив, содержащий список версий.N/ApageNumbernumberДаНомер текущей страницы.0pageSizenumberДаРазмер страницы.2totalElementsnumberДаВсего элементов.5totalPagesnumberДаВсего страниц.3

body.content[]

АтрибутТипОбязательностьОписаниеПримерversionIdnumberДаid версии.704372appNamestringДаНазвание приложения.Тест APIappTypestringДаТип приложения.MAIN или GAMEversionNamestringДаНомер версии.1.0versionCodenumberДаКод версии.6versionStatusstringДаСтатус версии.Возможные знaчения:

• ACTIVE – версия опубликована;

• PARTIAL_ACTIVE – версия опубликована на заданный процент пользователей;

• READY_FOR_PUBLICATION – версия одобрена модератором;

PREVIOUS_ACTIVE – предыдущая активная версия;

• ARCHIVED – версия находится в архиве,

• REJECTED_BY_MODERATOR – версия отклонена модератором;

• TAKEN_FOR_MODERATION – версия находится на модерации;

• MODERATION – версия ожидает действий от модератора;

• AUTO_CHECK – автоматическая проверка антивирусом Касперского;

• AUTO_CHECK_FAILED – автоматическая проверка не пропустила APK;

• DRAFT – черновик версии;

• DELETED_DRAFT – черновик удалён;

• REJECTED_BY_SECURITY – версия отклонена со стороны ИБ.publishTypestringДаТип публикации.Возможные значения:

• MANUAL;

• INSTANTLY;

• DELAYED.NewfilterTestingTypestringДаТип версии приложения.Возможные значения:

• null – релизная версия;

• alpha – альфа-версия.publishDateTimetimestamptzДавремя отложенной публикации2023-08-04T09:36:06.431+00:00sendDateForModertimestamptzДаВремя отправки на модерацию2023-08-11T12:03:06.303+00:00partialValuenumberДа% для частичной публикации.100whatsNewstringДаСведения об изменениях.Исправили багиpriceValuenumberДаЦена, если приложение платное.0paidbooleanДаПлатное ли приложение.true/false

Пример запроса

curl --location 'https://public-api.rustore.ru/public/v1/application/com.example.pblsh_v2/version?versionStatuses=ACTIVE,DRAFT&filterTestingType=ALPHA&page=0&size=2' \

--header 'accept: application/json' \

--header 'Public-Token: {YOURtoken}’



Пример ответа


{

"code": "OK",

"message": null,

"body": {

"content": [

{

"versionId": 704372,

"appName": "Тест АПИ",

"appType": "MAIN",

"versionName": "1.0",

"versionCode": 6,

"versionStatus": "ACTIVE",

"publishType": "MANUAL",

"testingType": alpha,

"publishDateTime": "2023-08-14T12:34:43.925+00:00",

"sendDateForModer": "2023-08-11T12:03:06.303+00:00",

"partialValue": 100,

"whatsNew": "Исправили баги",

"priceValue": 0,

"paid": false

},

{

"versionId": 704197,

"appName": "PO test API",

"appType": "MAIN",

"versionName": "1.0",

"versionCode": 1,

"versionStatus": "PREVIOUS_ACTIVE",

"publishType": "INSTANTLY",

"testingType": alpha,

"publishDateTime": "2023-08-04T09:36:06.431+00:00",

"sendDateForModer": "2023-08-04T09:20:23.551+00:00",

"partialValue": 100,

"whatsNew": "Первая версия",

"priceValue": 0,

"paid": false

}

],

"pageNumber": 0,

"pageSize": 2,

"totalElements": 2,

"totalPages": 1

},

"timestamp": "2023-08-14T15:38:50.413186769+03:00"

}», «Отправка на модерацию черновика версии приложения

Метод для отправки на модерацию черновика версии приложения.

предупреждение

Убедитесь, что файл не содержит новых чувствительных и/или запрещённых разрешений. (См. Типы разрешений)

Параметры взаимодействия

POST

https://public-api.rustore.ru/public/v1/application/{packageName}/version/{versionId}/commit?priorityUpdate={priorityUpdate}

АтрибутТипОбязателенРасположениеОписаниеPublic-TokenstringДаheaderТокен доступа к Public API Rustore.packageNamestringДаpathИмя пакета приложения.versionIdnumberДаpathВерсия приложения.priorityUpdatenumberНетqueryПриоритет обновления.


Возможные значения:

От 0 до 5, где 0 — минимальный, а 5 — максимальный.

По умолчанию равно 0.

Параметры ответа

АтрибутТипОбязателенОписаниеПримерcodestringДаКод ответа.error/OKmessagestringНетРасшифровка кода ответа.Детализация ошибки. Возможные значения:

• Загрузите хотя бы один основной APK-файл с сервисом отличным от HMS / Version must have at least one main non-HMS apk-file;

• Вы не можете загрузить файлы только с Huawei Mobile Services / Version must have not only HMS apk-file;

• Вы не загрузили APK при создании черновика / Packages for version with id = Is not found.timestamptimestamptzДаВремя ответа.2022-07-08T13:24:41.8328711+03:00», «Ручная публикация

Метод позволяет опубликовать версию, прошедшую модерацию вручную.

Ограничения:

опубликовать версию можно только после прохождения модерации;

опубликовать версию если тип публикации указан вручную.

Параметры взаимодействия

POST

https://public-api.rustore.ru/public/v1/application/{packageName}/version/{versionId}/publish

АтрибутТипОбязательностьРасположениеОписаниеPublic-TokenstringДаheaderТокен доступа к Public API Rustore.packageNamestringДаpathИмя пакета приложения.versionIdnumberДаpathВерсия приложения.

Параметры ответа

АтрибутТипОбязательностьОписаниеПримерcodestringДаКод ответа.error/OKmessagestringНетРасшифровка кода ответа.N/AtimestamptimestamptzДаВремя ответа.2022-07-08T13:24:41.8328711+03:00

Пример запроса

curl --location --request POST 'https://public-api.rustore.ru/public/v1/application/com.example.pblsh_v2/version/704372/publish' \

--header 'accept: application/json' \

--header 'Public-Token: {YOURtoken}'


Пример ответа

{

"code": "OK",

"message": null,

"body": null,

"timestamp": "2023-08-14T15:34:44.016339151+03:00"

}», «Удаление черновика

Метод для удаления созданных ранее черновиков.

примечание

Удалению подлежат только те версии, которые еще не были опубликованы.

Параметры взаимодействия

DELETE

https://public-api.rustore.ru/public/v1/application/{packageName}/version/{versionId}

АтрибутТипОбязателенРасположениеОписаниеPublic-TokenstringДаheaderТокен доступа к Public API Rustore.packageNamestringДаpathИмя пакета приложения.versionIdnumberДаpathВерсия приложения.

Параметры ответа

АтрибутТипОбязателенОписаниеПримерcodestringДаКод ответа.error/OKmessagestringНетРасшифровка кода ответа.N/AtimestamptimestamptzДаВремя ответа.2022-07-08T13:24:41.8328711+03:00

Пример запроса

curl --location --request DELETE

'https://public-api.rustore.ru/public/v1/application/com.package.example/version/123' \

--header 'Content-Type: application/json' \

--header 'Public-Token: {YOURtoken}'» 