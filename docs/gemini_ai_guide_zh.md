# Gemini API 快速入門指南

在此快速入門中，我們將說明如何安裝[程式庫](https://ai.google.dev/gemini-api/docs/libraries)，以及如何提出第一個 Gemini API 請求。

## 開始之前

您需要有 Gemini API 金鑰。如果您沒有金鑰，可以[在 Google AI Studio 免費取得](https://aistudio.google.com/app/apikey)。

## 安裝 Google GenAI SDK

使用 [Python 3.9 以上版本](https://www.python.org/downloads/)，並透過下列 [pip 指令](https://packaging.python.org/en/latest/tutorials/installing-packages/)安裝 [`google-genai` 套件](https://pypi.org/project/google-genai/)：

```
pip install -q -U google-genai
```

使用 [Node.js v18 以上版本](https://nodejs.org/en/download/package-manager)，並透過下列 [npm 指令](https://docs.npmjs.com/downloading-and-installing-node-js-and-npm)安裝 [Google Gen AI SDK for TypeScript 和 JavaScript](https://www.npmjs.com/package/@google/genai)：

```
npm install @google/genai
```

使用 [go get 指令](https://go.dev/doc/code)，在模組目錄中安裝 [google.golang.org/genai](https://pkg.go.dev/google.golang.org/genai)：

```
go get google.golang.org/genai
```

如果使用 Maven，您可以透過在相依項目中新增以下內容，安裝 [google-genai](https://github.com/googleapis/java-genai)：

```
<dependencies>
  <dependency>
    <groupId>com.google.genai</groupId>
    <artifactId>google-genai</artifactId>
    <version>1.0.0</version>
  </dependency>
</dependencies>
```

### 在 Apps Script 中設定 API 金鑰

1. 前往 [script.new](https://script.google.com/u/0/home/projects/create) 建立新的 Apps Script 專案。
2. 點擊**無標題的專案**。
3. 將 Apps Script 專案名稱變更為 **AI Studio**，然後點擊**重新命名**。
4. 設定 [API 金鑰](https://developers.google.com/apps-script/guides/properties#manage_script_properties_manually)：
   1. 在左側點擊**專案設定** ![專案設定圖示](https://fonts.gstatic.com/s/i/short-term/release/googlesymbols/settings/default/24px.svg)。
   2. 在**指令碼屬性**底下，點擊**新增指令碼屬性**。
   3. 在**屬性**中輸入金鑰名稱 `GEMINI_API_KEY`。
   4. 在**值**中輸入 API 金鑰的值。
   5. 點擊**儲存指令碼屬性**。
5. 將 `Code.gs` 檔案的內容替換為下列程式碼。

## 傳送第一個請求

下列範例使用 [`generateContent`](https://ai.google.dev/api/generate-content#method:-models.generatecontent) 方法，透過 Gemini 3.5 Flash-Lite 模型向 Gemini API 發送請求。

將 [API 金鑰](https://ai.google.dev/gemini-api/docs/api-key#set-api-env-var)設定為環境變數 `GEMINI_API_KEY` 時，[Gemini API 程式庫](https://ai.google.dev/gemini-api/docs/libraries)在用戶端使用時會自動擷取。否則，在初始化用戶端時需要[以引數方式傳遞 API 金鑰](https://ai.google.dev/gemini-api/docs/api-key#provide-api-key-explicitly)。

Gemini API 文件中的所有程式碼範例都假設環境變數 `GEMINI_API_KEY` 已設定。

```python
from google import genai

# 用戶端從環境變數 `GEMINI_API_KEY` 取得 API 金鑰
client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite", contents="用幾句話解釋 AI 如何運作"
)
print(response.text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

// 用戶端從環境變數 `GEMINI_API_KEY` 取得 API 金鑰
const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: "用幾句話解釋 AI 如何運作",
  });
  console.log(response.text);
}

main();
```

```go
package main

import (
    "context"
    "fmt"
    "log"
    "google.golang.org/genai"
)

func main() {
    ctx := context.Background()
    // 用戶端從環境變數 `GEMINI_API_KEY` 取得 API 金鑰
    client, err := genai.NewClient(ctx, nil)
    if err != nil {
        log.Fatal(err)
    }

    result, err := client.Models.GenerateContent(
        ctx,
        "gemini-3.5-flash-lite",
        genai.Text("用幾句話解釋 AI 如何運作"),
        nil,
    )
    if err != nil {
        log.Fatal(err)
    }
    fmt.Println(result.Text())
}
```

```java
package com.example;

import com.google.genai.Client;
import com.google.genai.types.GenerateContentResponse;

public class GenerateTextFromTextInput {
  public static void main(String[] args) {
    // 用戶端從環境變數 `GEMINI_API_KEY` 取得 API 金鑰
    Client client = new Client();

    GenerateContentResponse response =
        client.models.generateContent(
            "gemini-3.5-flash-lite",
            "用幾句話解釋 AI 如何運作",
            null);

    System.out.println(response.text());
  }
}
```

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "用幾句話解釋 AI 如何運作"
          }
        ]
      }
    ]
  }'
```

## 許多程式碼範例預設啟用了「思考」功能

此網站許多程式碼範例都使用 [Gemini 3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/models#gemini-3.5-flash-lite) 模型。此模型預設啟用「思考」功能以提升答案品質。這可能會增加回應時間和 Token 使用量。如果您優先考慮速度或想降低成本，可以如下列範例所示，將思考預算設定為零以停用此功能。如需詳細資訊，請參閱[思考指南](https://ai.google.dev/gemini-api/docs/thinking#set-budget)。

```python
from google import genai
from google.genai import types

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="用幾句話解釋 AI 如何運作",
    config=types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_budget=0) # 停用思考
    ),
)
print(response.text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: "用幾句話解釋 AI 如何運作",
    config: {
      thinkingConfig: {
        thinkingBudget: 0, // 停用思考
      },
    }
  });
  console.log(response.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  result, _ := client.Models.GenerateContent(
      ctx,
      "gemini-3.5-flash-lite",
      genai.Text("用幾句話解釋 AI 如何運作"),
      &genai.GenerateContentConfig{
        ThinkingConfig: &genai.ThinkingConfig{
            ThinkingBudget: int32(0), // 停用思考
        },
      }
  )

  fmt.Println(result.Text())
}
```

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "用幾句話解釋 AI 如何運作"
          }
        ]
      }
    ],
    "generationConfig": {
      "thinkingConfig": {
        "thinkingBudget": 0
      }
    }
  }'
```

## 後續步驟

現在您已經建立了第一個 API 請求，請參閱下列展示 Gemini 功能的指南：

- [思考](https://ai.google.dev/gemini-api/docs/thinking)
- [文字生成](https://ai.google.dev/gemini-api/docs/text-generation)
- [視覺](https://ai.google.dev/gemini-api/docs/vision)
- [長上下文](https://ai.google.dev/gemini-api/docs/long-context)
- [嵌入](https://ai.google.dev/gemini-api/docs/embeddings)

除非另有記載，否則此頁面的內容是依照 [Creative Commons 姓名標示 4.0 授權](https://creativecommons.org/licenses/by/4.0/)提供的。程式碼範例依照 [Apache 2.0 授權](https://www.apache.org/licenses/LICENSE-2.0)提供的。詳情請參閱 [Google Developers 網站政策](https://developers.google.com/site-policies)。Java 是 Oracle 及其關聯公司的註冊商標。

---

## Gemini API 概述

Gemini API 使用 Gemini 模型，能夠從文字、圖像、視訊和音訊等各種輸入產生文字輸出。

以下是接收單一文字輸入的基本範例：

```python
from google import genai

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="AI 如何運作？"
)
print(response.text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: "AI 如何運作？",
  });
  console.log(response.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  result, _ := client.Models.GenerateContent(
      ctx,
      "gemini-3.5-flash-lite",
      genai.Text("AI 如何運作？"),
      nil,
  )

  fmt.Println(result.Text())
}
```

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "AI 如何運作？"
          }
        ]
      }
    ]
  }'
```

## Gemini 的思考功能

Flash 和 Pro 模型預設啟用「思考」功能以提升品質。這可能導致執行時間更長和 Token 使用量增加。

使用對應的 Flash 模型時，您可以將思考預算設定為零來停用思考功能。

如需詳細資訊，請參閱[思考指南](https://ai.google.dev/gemini-api/docs/thinking#set-budget)。

```python
from google import genai
from google.genai import types

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="AI 如何運作？",
    config=types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_budget=0) # 停用思考
    ),
)
print(response.text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: "AI 如何運作？",
    config: {
      thinkingConfig: {
        thinkingBudget: 0, // 停用思考
      },
    }
  });
  console.log(response.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  result, _ := client.Models.GenerateContent(
      ctx,
      "gemini-3.5-flash-lite",
      genai.Text("AI 如何運作？"),
      &genai.GenerateContentConfig{
        ThinkingConfig: &genai.ThinkingConfig{
            ThinkingBudget: int32(0), // 停用思考
        },
      }
  )

  fmt.Println(result.Text())
}
```

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "AI 如何運作？"
          }
        ]
      }
    ],
    "generationConfig": {
      "thinkingConfig": {
        "thinkingBudget": 0
      }
    }
  }'
```

## 系統指令和其他設定

您可以使用系統指令來控制 Gemini 模型的行為。為此，請傳遞 [`GenerateContentConfig`](https://ai.google.dev/api/generate-content#v1beta.GenerationConfig) 物件。

```python
from google import genai
from google.genai import types

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(
        system_instruction="你是一隻貓。你的名字是 Neko。"),
    contents="你好"
)

print(response.text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: "你好",
    config: {
      systemInstruction: "你是一隻貓。你的名字是 Neko。",
    },
  });
  console.log(response.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  config := &genai.GenerateContentConfig{
      SystemInstruction: genai.NewContentFromText("你是一隻貓。你的名字是 Neko。", genai.RoleUser),
  }

  result, _ := client.Models.GenerateContent(
      ctx,
      "gemini-3.5-flash-lite",
      genai.Text("你好"),
      config,
  )

  fmt.Println(result.Text())
}
```

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{
    "system_instruction": {
      "parts": [
        {
          "text": "你是一隻貓。你的名字是 Neko。"
        }
      ]
    },
    "contents": [
      {
        "parts": [
          {
            "text": "你好"
          }
        ]
      }
    ]
  }'
```

[`GenerateContentConfig`](https://ai.google.dev/api/generate-content#v1beta.GenerationConfig) 物件也可以用來覆寫預設的生成參數，例如[溫度](https://ai.google.dev/api/generate-content#v1beta.GenerationConfig)。

```python
from google import genai
from google.genai import types

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=["解釋 AI 如何運作"],
    config=types.GenerateContentConfig(
        temperature=0.1
    )
)
print(response.text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: "解釋 AI 如何運作",
    config: {
      temperature: 0.1,
    },
  });
  console.log(response.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  temp := float32(0.9)
  topP := float32(0.5)
  topK := float32(20.0)

  config := &genai.GenerateContentConfig{
    Temperature:       &temp,
    TopP:              &topP,
    TopK:              &topK,
    ResponseMIMEType:  "application/json",
  }

  result, _ := client.Models.GenerateContent(
    ctx,
    "gemini-3.5-flash-lite",
    genai.Text("燕子的平均大小是多少？"),
    config,
  )

  fmt.Println(result.Text())
}
```

```bash
curl https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "解釋 AI 如何運作"
          }
        ]
      }
    ],
    "generationConfig": {
      "stopSequences": [
        "Title"
      ],
      "temperature": 1.0,
      "topP": 0.8,
      "topK": 10
    }
  }'
```

如需可配置參數及其說明的完整列表，請參閱 API 參考中的 [`GenerateContentConfig`](https://ai.google.dev/api/generate-content#v1beta.GenerationConfig)。

## 多模態輸入

Gemini API 支援多模態輸入，因此您可以組合文字和媒體檔案。下列範例展示如何提供影像：

```python
from PIL import Image
from google import genai

client = genai.Client()

image = Image.open("/path/to/organ.png")
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=[image, "告訴我這個樂器的資訊"]
)
print(response.text)
```

```javascript
import {
  GoogleGenAI,
  createUserContent,
  createPartFromUri,
} from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const image = await ai.files.upload({
    file: "/path/to/organ.png",
  });
  const response = await ai.models.generateContent({
    model: "gemini-3.5-flash-lite",
    contents: [
      createUserContent([
        "告訴我這個樂器的資訊",
        createPartFromUri(image.uri, image.mimeType),
      ]),
    ],
  });
  console.log(response.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  imagePath := "/path/to/organ.jpg"
  imgData, _ := os.ReadFile(imagePath)

  parts := []*genai.Part{
      genai.NewPartFromText("告訴我這個樂器的資訊"),
      &genai.Part{
          InlineData: &genai.Blob{
              MIMEType: "image/jpeg",
              Data:     imgData,
          },
      },
  }

  contents := []*genai.Content{
      genai.NewContentFromParts(parts, genai.RoleUser),
  }

  result, _ := client.Models.GenerateContent(
      ctx,
      "gemini-3.5-flash-lite",
      contents,
      nil,
  )

  fmt.Println(result.Text())
}
```

```bash
# 使用暫存檔來儲存 base64 編碼的圖片資料
TEMP_B64=$(mktemp)
trap 'rm -f "$TEMP_B64"' EXIT
base64 $B64FLAGS $IMG_PATH > "$TEMP_B64"

# 使用暫存檔來儲存 JSON 酬載
TEMP_JSON=$(mktemp)
trap 'rm -f "$TEMP_JSON"' EXIT

cat > "$TEMP_JSON" << EOF
{
  "contents": [
    {
      "parts": [
        {
          "text": "告訴我這個樂器的資訊"
        },
        {
          "inline_data": {
            "mime_type": "image/jpeg",
            "data": "$(cat "$TEMP_B64")"
          }
        }
      ]
    }
  ]
}
EOF

curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d "@$TEMP_JSON"
```

```javascript
// 有關如何設定 API 金鑰的說明，請參閱 https://developers.google.com/apps-script/guides/properties
const apiKey = PropertiesService.getScriptProperties().getProperty('GEMINI_API_KEY');

function main() {
  const imageUrl = 'http://image/url';
  const image = getImageData(imageUrl);
  const payload = {
    contents: [
      {
        parts: [
          { image },
          { text: '告訴我這個樂器的資訊' },
        ],
      },
    ],
  };

  const url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent';
  const options = {
    method: 'POST',
    contentType: 'application/json',
    headers: {
      'x-goog-api-key': apiKey,
    },
    payload: JSON.stringify(payload)
  };

  const response = UrlFetchApp.fetch(url, options);
  const data = JSON.parse(response);
  const content = data['candidates'][0]['content']['parts'][0]['text'];
  console.log(content);
}

function getImageData(url) {
  const blob = UrlFetchApp.fetch(url).getBlob();

  return {
    mimeType: blob.getContentType(),
    data: Utilities.base64Encode(blob.getBytes())
  };
}
```

如需提供影像的其他方法和更多進階影像處理，請參閱[影像辨識指南](https://ai.google.dev/gemini-api/docs/image-understanding)。此 API 也支援[文件](https://ai.google.dev/gemini-api/docs/document-processing)、[視訊](https://ai.google.dev/gemini-api/docs/video-understanding)和[音訊](https://ai.google.dev/gemini-api/docs/audio)輸入與理解。

## 串流回應

依預設，模型只在整個生成過程完成後才傳回回應。

若要獲得更順暢的互動體驗，您可以使用串流功能，在每產生一個 [`GenerateContentResponse`](https://ai.google.dev/api/generate-content#v1beta.GenerateContentResponse) 實例時逐段接收。

```python
from google import genai

client = genai.Client()

response = client.models.generate_content_stream(
    model="gemini-3.5-flash-lite",
    contents=["解釋 AI 如何運作"]
)
for chunk in response:
    print(chunk.text, end="")
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const response = await ai.models.generateContentStream({
    model: "gemini-3.5-flash-lite",
    contents: "解釋 AI 如何運作",
  });

  for await (const chunk of response) {
    console.log(chunk.text);
  }
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  stream := client.Models.GenerateContentStream(
      ctx,
      "gemini-3.5-flash-lite",
      genai.Text("寫一個關於魔法背包的故事。"),
      nil,
  )

  for chunk, _ := range stream {
      part := chunk.Candidates[0].Content.Parts[0]
      fmt.Print(part.Text)
  }
}
```

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:streamGenerateContent?alt=sse" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  --no-buffer \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "解釋 AI 如何運作"
          }
        ]
      }
    ]
  }'
```

## 多輪對話（聊天）

Google SDK 提供將多個提示和回應收集到聊天中的功能。這使得追蹤對話紀錄變得容易。

```python
from google import genai

client = genai.Client()
chat = client.chats.create(model="gemini-3.5-flash-lite")

response = chat.send_message("我家裡有 2 隻狗。")
print(response.text)

response = chat.send_message("我家裡有多少隻爪子？")
print(response.text)

for message in chat.get_history():
    print(f'角色 - {message.role}',end=": ")
    print(message.parts[0].text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const chat = ai.chats.create({
    model: "gemini-3.5-flash-lite",
    history: [
      {
        role: "user",
        parts: [{ text: "你好" }],
      },
      {
        role: "model",
        parts: [{ text: "很高興認識你。你想了解什麼？" }],
      },
    ],
  });

  const response1 = await chat.sendMessage({
    message: "我家裡有 2 隻狗。",
  });
  console.log("聊天回應 1:", response1.text);

  const response2 = await chat.sendMessage({
    message: "我家裡有多少隻爪子？",
  });
  console.log("聊天回應 2:", response2.text);
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  history := []*genai.Content{
      genai.NewContentFromText("嗨，很高興認識你！我家裡有 2 隻狗。", genai.RoleUser),
      genai.NewContentFromText("很高興認識你。你想了解什麼？", genai.RoleModel),
  }

  chat, _ := client.Chats.Create(ctx, "gemini-3.5-flash-lite", nil, history)
  res, _ := chat.SendMessage(ctx, genai.Part{Text: "我家裡有多少隻爪子？"})

  if len(res.Candidates) > 0 {
      fmt.Println(res.Candidates[0].Content.Parts[0].Text)
  }
}
```

```bash
curl https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "role": "user",
        "parts": [
          {
            "text": "你好"
          }
        ]
      },
      {
        "role": "model",
        "parts": [
          {
            "text": "很高興認識你。你想了解什麼？"
          }
        ]
      },
      {
        "role": "user",
        "parts": [
          {
            "text": "我家裡有兩隻狗。我家裡有多少隻爪子？"
          }
        ]
      }
    ]
  }'
```

```javascript
// 有關如何設定 API 金鑰的說明，請參閱 https://developers.google.com/apps-script/guides/properties
const apiKey = PropertiesService.getScriptProperties().getProperty('GEMINI_API_KEY');

function main() {
  const payload = {
    contents: [
      {
        role: 'user',
        parts: [
          { text: '你好' },
        ],
      },
      {
        role: 'model',
        parts: [
          { text: '很高興認識你。你想了解什麼？' },
        ],
      },
      {
        role: 'user',
        parts: [
          { text: '我家裡有兩隻狗。我家裡有多少隻爪子？' },
        ],
      },
    ],
  };

  const url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent';
  const options = {
    method: 'POST',
    contentType: 'application/json',
    headers: {
      'x-goog-api-key': apiKey,
    },
    payload: JSON.stringify(payload)
  };

  const response = UrlFetchApp.fetch(url, options);
  const data = JSON.parse(response);
  const content = data['candidates'][0]['content']['parts'][0]['text'];
  console.log(content);
}
```

串流也可以用於多輪對話。

```python
from google import genai

client = genai.Client()
chat = client.chats.create(model="gemini-3.5-flash-lite")

response = chat.send_message_stream("我家裡有 2 隻狗。")
for chunk in response:
    print(chunk.text, end="")

response = chat.send_message_stream("我家裡有多少隻爪子？")
for chunk in response:
    print(chunk.text, end="")

for message in chat.get_history():
    print(f'角色 - {message.role}', end=": ")
    print(message.parts[0].text)
```

```javascript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({});

async function main() {
  const chat = ai.chats.create({
    model: "gemini-3.5-flash-lite",
    history: [
      {
        role: "user",
        parts: [{ text: "你好" }],
      },
      {
        role: "model",
        parts: [{ text: "很高興認識你。你想了解什麼？" }],
      },
    ],
  });

  const stream1 = await chat.sendMessageStream({
    message: "我家裡有 2 隻狗。",
  });
  for await (const chunk of stream1) {
    console.log(chunk.text);
    console.log("_".repeat(80));
  }

  const stream2 = await chat.sendMessageStream({
    message: "我家裡有多少隻爪子？",
  });
  for await (const chunk of stream2) {
    console.log(chunk.text);
    console.log("_".repeat(80));
  }
}

await main();
```

```go
package main

import (
  "context"
  "fmt"
  "os"
  "google.golang.org/genai"
)

func main() {

  ctx := context.Background()
  client, err := genai.NewClient(ctx, nil)
  if err != nil {
      log.Fatal(err)
  }

  history := []*genai.Content{
      genai.NewContentFromText("嗨，很高興認識你！我家裡有 2 隻狗。", genai.RoleUser),
      genai.NewContentFromText("很高興認識你。你想了解什麼？", genai.RoleModel),
  }

  chat, _ := client.Chats.Create(ctx, "gemini-3.5-flash-lite", nil, history)
  stream := chat.SendMessageStream(ctx, genai.Part{Text: "我家裡有多少隻爪子？"})

  for chunk, _ := range stream {
      part := chunk.Candidates[0].Content.Parts[0]
      fmt.Print(part.Text)
  }
}
```

```bash
curl https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:streamGenerateContent?alt=sse \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  -X POST \
  -d '{
    "contents": [
      {
        "role": "user",
        "parts": [
          {
            "text": "你好"
          }
        ]
      },
      {
        "role": "model",
        "parts": [
          {
            "text": "很高興認識你。你想了解什麼？"
          }
        ]
      },
      {
        "role": "user",
        "parts": [
          {
            "text": "我家裡有兩隻狗。我家裡有多少隻爪子？"
          }
        ]
      }
    ]
  }'
```

```javascript
// 有關如何設定 API 金鑰的說明，請參閱 https://developers.google.com/apps-script/guides/properties
const apiKey = PropertiesService.getScriptProperties().getProperty('GEMINI_API_KEY');

function main() {
  const payload = {
    contents: [
      {
        role: 'user',
        parts: [
          { text: '你好' },
        ],
      },
      {
        role: 'model',
        parts: [
          { text: '很高興認識你。你想了解什麼？' },
        ],
      },
      {
        role: 'user',
        parts: [
          { text: '我家裡有兩隻狗。我家裡有多少隻爪子？' },
        ],
      },
    ],
  };

  const url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:streamGenerateContent';
  const options = {
    method: 'POST',
    contentType: 'application/json',
    headers: {
      'x-goog-api-key': apiKey,
    },
    payload: JSON.stringify(payload)
  };

  const response = UrlFetchApp.fetch(url, options);
  const data = JSON.parse(response);
  const content = data['candidates'][0]['content']['parts'][0]['text'];
  console.log(content);
}
```

## 支援的模型

Gemini 系列的所有模型都支援文字生成。如需有關模型及其功能的詳細資訊，請參閱[模型](https://ai.google.dev/gemini-api/docs/models)頁面。

## 最佳實務

### 提示詞訣竅

對於基本文字生成，通常即使沒有範例、系統指令或特定格式，[零樣本提示](https://ai.google.dev/gemini-api/docs/prompting-strategies#few-shot)也就足夠了。

如需更自訂的輸出：

- 使用[系統指令](https://ai.google.dev/gemini-api/docs#system-instructions)來引導模型。
- 提供一些輸入和輸出範例來引導模型。這也稱為少樣本提示。

如需其他訣竅，請參閱[提示工程指南](https://ai.google.dev/gemini/docs/prompting-strategies)。

### 結構化輸出

有時您可能需要結構化輸出，例如 JSON。如需詳細資訊，請參閱[結構化輸出](https://ai.google.dev/gemini-api/docs/structured-output)指南。

## 後續步驟

- 試試 [Gemini API 快速入門 Colab](https://colab.research.google.com/github/google-gemini/cookbook/blob/main/quickstarts/Get_started.ipynb)。
- 探索 Gemini 的[影像](https://ai.google.dev/gemini-api/docs/image-understanding)、[視訊](https://ai.google.dev/gemini-api/docs/video-understanding)、[音訊](https://ai.google.dev/gemini-api/docs/audio)和[文件理解功能](https://ai.google.dev/gemini-api/docs/document-processing)。
- 瞭解多模態[檔案提示策略](https://ai.google.dev/gemini-api/docs/files#prompt-guide)。

---

除非另有記載，否則此頁面的內容是依照 [Creative Commons 姓名標示 4.0 授權](https://creativecommons.org/licenses/by/4.0/)提供的。程式碼範例依照 [Apache 2.0 授權](https://www.apache.org/licenses/LICENSE-2.0)提供的。詳情請參閱 [Google Developers 網站政策](https://developers.google.com/site-policies)。Java 是 Oracle 及其關聯公司的註冊商標。
