# Mini Git

Python으로 구현한 메모리 기반 CLI 버전 관리 프로그램입니다.
커밋 메타데이터와 부모 관계를 DAG로 관리하고, 위상 정렬, BFS, DFS, 역색인, 삽입 정렬을 이용해 커밋 이력을 조회합니다.

## 1. 개발 환경 및 실행 방법

- Python 3.10 이상
- Python 표준 라이브러리만 사용 (별도 패키지 설치 불필요)
- 실행 검증 환경: Python 3.13.5 (Python 3.10 문법 검사도 수행)

```bash
python --version
python main.py
```

실행하면 `mini-git>` 프롬프트가 표시됩니다. `exit` 또는 `quit`으로 종료합니다.

## 2. 프로젝트 구조

```text
mini-git/
├── main.py    # 저장소 관리, 탐색, 검색, 정렬, CLI
└── README.md  # 실행 방법, 구현 설명 및 시연 가이드
```

## 3. 지원 명령어

| 명령어 | 설명 |
| --- | --- |
| `INIT <user_name>` | 저장소 초기화, main 브랜치 생성, HEAD 및 작성자 설정 |
| `BRANCH <branch_name>` | 현재 브랜치의 마지막 커밋에서 새 브랜치 생성 |
| `SWITCH <branch_name>` | 현재 브랜치 전환 |
| `COMMIT <message>` | 현재 브랜치의 마지막 커밋을 부모로 새 커밋 생성 |
| `LOG` | 저장소 전체 커밋을 부모 우선 위상 정렬로 출력 |
| `PATH <commit1> <commit2>` | 두 커밋의 무방향 최단 경로 출력 |
| `ANCESTORS <commit_hash>` | 자기 자신을 제외한 모든 조상 커밋 출력 |
| `SEARCH <keyword>` | 키워드 또는 연속된 검색 문구와 일치하는 커밋 조회 |
| `SEARCH --author=<name>` | 작성자 이름이 일치하는 커밋 조회 |
| `LOG --sort-by=date` | 생성 시간 오름차순 정렬 |
| `LOG --sort-by=author` | 작성자 이름 사전순 정렬 |
| `exit` / `quit` | 프로그램 종료 |

명령어 이름은 대소문자를 구분하지 않습니다. 공백을 포함하는 인자는 따옴표로 감쌉니다. 예: `INIT "Alice Kim"`, `COMMIT "Add login feature"`, `SEARCH "login feature"`, `SEARCH --author="Alice Kim"`.
옵션 이름과 값, 브랜치 이름, 작성자 이름은 대소문자를 구분합니다. 키워드는 소문자로 정규화합니다.

## 4. 핵심 자료구조 및 알고리즘

### 4.1. 커밋 그래프 및 브랜치

| 자료구조 | 역할 |
| --- | --- |
| `Commit` | hash, message, author, timestamp, parents 저장 |
| `commits` | 커밋 해시를 키로 사용하는 딕셔너리 |
| `branches` | 브랜치 이름과 마지막 커밋 해시를 연결하는 딕셔너리 |
| `head` | 현재 브랜치 이름 |
| `keyword_index` | 키워드별 커밋 해시 목록 |
| `author_index` | 작성자별 커밋 해시 목록 |

커밋은 이미 존재하는 커밋만 부모로 참조하므로 순환이 발생하지 않습니다. 이처럼 방향이 있고 순환이 없는 그래프를 DAG(Directed Acyclic Graph)라고 합니다.
브랜치는 별도의 커밋 저장 공간이 아니라 마지막 커밋을 가리키는 참조입니다. HEAD는 현재 브랜치를 가리킵니다.
커밋 해시는 증가 카운터로 생성하며, 같은 실행 세션에서 INIT을 다시 수행해도 카운터는 유지합니다.

```mermaid
graph TD
    H[HEAD] --> M[main]
    M --> C4[000004]
    F[feature] --> C2[000002]
    C4 --> C3[000003]
    C3 --> C1[000001]
    C2 --> C1
```

화살표는 참조 방향을 의미합니다. 위 예시에서 main의 이력은 `000001 → 000003 → 000004`, feature의 이력은 `000001 → 000002`입니다.

### 4.2. 위상 정렬 — LOG

`topological_sort()`는 Kahn 알고리즘을 사용합니다. 부모에서 자식으로 향하는 간선을 구성하고, 아직 출력되지 않은 부모의 수가 0인 커밋을 큐에 넣습니다. 큐에서 커밋을 꺼낼 때 자식의 진입 차수를 감소시켜 모든 부모가 자식보다 먼저 출력되도록 합니다.
기본 LOG는 현재 브랜치뿐 아니라 저장소 전체를 조회합니다.

### 4.3. BFS — PATH

`find_shortest_path()`는 커밋과 부모의 연결을 무방향 인접 리스트로 구성합니다. FIFO 큐를 사용하여 출발점에서 가까운 커밋부터 탐색하므로 간선 수가 가장 적은 경로를 찾을 수 있습니다.
이웃 커밋을 삽입 정렬로 해시 사전순 정렬하여 최단 경로가 여러 개이면 사전순으로 앞선 경로를 선택합니다. 이전 노드를 기록해 도착점에서 출발점까지 역추적합니다. 연결되지 않았다면 `No path`를 출력합니다.

### 4.4. DFS — ANCESTORS

`find_ancestors()`는 리스트를 스택으로 사용하여 부모 방향으로 탐색합니다. 방문한 커밋은 집합(set)에 저장해 공통 조상을 중복 출력하지 않습니다. 자기 자신은 결과에서 제외합니다.

### 4.5. 역색인 — SEARCH

`_index_commit()`은 커밋 생성 시 메시지를 `lower().split()`으로 정규화하고 키워드별 및 작성자별 해시 목록을 갱신합니다. 동일 커밋의 반복 키워드는 한 번만 등록합니다.

| 키워드 | 커밋 해시 목록 예시 |
| --- | --- |
| login | 000002, 000004 |
| payment | 000003 |
| feature | 000002, 000003, 000004 |

`search login`은 모든 커밋을 순회하지 않고 `keyword_index['login']`에 해당하는 해시 목록을 조회합니다. 공백을 포함한 검색은 각 토큰의 해시 목록 교집합을 구하고 후보 메시지에서 연속된 토큰이 일치하는지 확인합니다. 부분 문자열 검색은 지원하지 않습니다.
작성자 검색은 `author_index`를 사용합니다.

### 4.6. 삽입 정렬 — LOG 정렬 옵션 및 PATH

`insertion_sort()`는 앞쪽의 정렬된 영역에서 현재 원소가 들어갈 위치를 찾아 삽입하는 방식입니다. 비교 기준을 전달받아 날짜, 작성자, 해시를 정렬할 수 있습니다.
비교 기준값이 더 큰 원소만 이동시키므로 동률일 때 기존 순서를 유지하는 안정 정렬입니다. 원본 리스트를 복사하여 정렬하며 Python의 `sorted()`와 `list.sort()`는 사용하지 않습니다.

기본 LOG는 위상 순서를 보장하지만 `--sort-by` 옵션은 날짜 또는 작성자 기준을 우선합니다. 옵션 결과가 모든 경우에 위상 순서를 보장하는 것은 아닙니다.

## 5. 시간복잡도

V는 커밋 수, E는 부모 연결 수, N은 정렬 대상 수, K는 검색 결과 수, d(v)는 커밋 v의 무방향 이웃 수입니다. 문자열 비교·해시 비용과 출력 비용은 별도로 고려합니다.

| 기능 | 시간복잡도 |
| --- | --- |
| 커밋·브랜치 해시맵 조회 | 평균 O(1) |
| 위상 정렬 | O(V + E) |
| BFS 자체 | O(V + E) |
| PATH 전체 (이웃 삽입 정렬 포함) | 최악 O(V + E + Σ d(v)²) |
| DFS 조상 탐색 | O(V + E) 상한 |
| 단일 키워드·작성자 검색 | 평균 O(1 + K), 검색어 처리 비용 제외 |
| 삽입 정렬 | 최선 O(N), 평균·최악 O(N²) |
| LOG 정렬 옵션 | 최악 O(V + E + V²) |

삽입 정렬 자체의 제자리 이동은 상수 공간을 사용하지만, 이 구현은 원본 보호를 위해 리스트를 복사하므로 추가 공간 O(N)을 사용합니다. 복수 키워드 검색은 인덱스 목록의 교집합 비용과 후보 메시지의 연속 토큰 비교 비용이 추가됩니다.

## 6. 평가 시연 및 실행 검증

아래 명령어는 새 프로세스에서 순서대로 실행합니다. 프롬프트(`mini-git>`)는 직접 입력하지 않습니다. 커밋 해시는 새 실행 기준이며 출력 시간은 실행 시점에 따라 다릅니다.

### 6.1. 저장소 및 테스트 데이터 생성

```text
INIT "Alice Kim"
LOG
BRANCH empty
COMMIT "Initial commit"
BRANCH feature
SWITCH feature
COMMIT "Add login feature"
SWITCH main
COMMIT "Add payment feature"
COMMIT "Update login feature"
```

| 확인 항목 | 예상 결과 |
| --- | --- |
| INIT | main 브랜치 및 Alice Kim 작성자 설정 |
| 최초 LOG | No commits |
| main의 마지막 커밋 | 000004 |
| feature의 마지막 커밋 | 000002 |
| empty 브랜치 | 아직 커밋 없음 |

empty는 첫 커밋 전에 만들어 No path 검증에 활용합니다.

### 6.2. 로그, 탐색, 검색, 정렬 시연

```text
LOG
PATH 000002 000004
PATH 000001 000001
ANCESTORS 000004
ANCESTORS 000001
SEARCH LOGIN
SEARCH "login feature"
SEARCH --author="Alice Kim"
SEARCH database
SEARCH --author=Bob
LOG --sort-by=date
LOG --sort-by=author
```

| 명령어 | 확인 결과 |
| --- | --- |
| `LOG` | 000001, 000002, 000003, 000004 순서 |
| `PATH 000002 000004` | Path: 000002 -> 000001 -> 000003 -> 000004 |
| `PATH 000001 000001` | Path: 000001 |
| `ANCESTORS 000004` | 000003, 000001 |
| `ANCESTORS 000001` | No ancestors |
| `SEARCH LOGIN` | 000002, 000004 (2건) |
| `SEARCH "login feature"` | 000002, 000004 (2건) |
| `SEARCH --author="Alice Kim"` | 전체 4건 |
| `SEARCH database` / `SEARCH --author=Bob` | No commits found |
| `LOG --sort-by=date` | 생성 시간 오름차순 |
| `LOG --sort-by=author` | 작성자 이름 사전순, 동일 작성자는 기존 순서 유지 |

로그 및 검색 결과에는 해시, 작성자, 생성 시간, 메시지가 출력됩니다.

### 6.3. 경로가 없는 경우

앞선 시연을 종료하지 않은 상태에서 실행합니다.

```text
SWITCH empty
COMMIT "Independent root commit"
PATH 000001 000005
```

```text
mini-git> SWITCH empty
Switched to branch: empty
mini-git> COMMIT "Independent root commit"
[empty 000005] Independent root commit
mini-git> PATH 000001 000005
No path
```

### 6.4. 예외 처리 및 종료

| 입력 | 기대 결과 |
| --- | --- |
| `SWITCH missing` | Unknown branch: missing |
| `BRANCH feature` | Branch already exists: feature |
| `PATH 000001 999999` | Unknown commit: 999999 |
| `ANCESTORS 999999` | Unknown commit: 999999 |
| `COMMIT` | Invalid args |
| `COMMIT "unclosed` | Invalid args |
| `SEARCH --author=` | Invalid args |
| `LOG --sort-by=message` | Invalid args |
| `hello` | Unknown command: hello |
| `QUIT` | 정상 종료 |

초기화 전 LOG 등을 실행하면 `Repository not initialized`를 출력합니다.

### 6.5. 복수 작성자 및 복수 최단 경로 검증 (필요 시)

명세상 작성자 변경 및 Merge 명령은 필수가 아니므로 CLI만으로 복수 작성자와 복수 최단 경로를 구성할 수 없습니다. 아래는 제출 파일을 수정하지 않고 Python 대화형 인터프리터에서 검증하는 방법입니다. 먼저 Mini Git을 종료한 뒤 프로젝트 디렉터리에서 `python`을 실행합니다.

```python
import datetime
from main import Commit, MiniGit, find_shortest_path

repo = MiniGit()
repo.initialize('Zoe')
repo.create_commit('First')
repo.author = 'Alice'
repo.create_commit('Second')
repo.create_commit('Third')
[(c.hash, c.author) for c in repo.get_log('author')]
# [('000002', 'Alice'), ('000003', 'Alice'), ('000001', 'Zoe')]

[c.hash for c in repo.search_by_author('Alice')]
# ['000002', '000003']

t = datetime.datetime.now()
commits = {
    '000001': Commit('000001', 'Root', 'Alice', t, []),
    '000003': Commit('000003', 'Right', 'Alice', t, ['000001']),
    '000002': Commit('000002', 'Left', 'Alice', t, ['000001']),
    '000004': Commit('000004', 'End', 'Alice', t, ['000003', '000002']),
}
find_shortest_path(commits, '000001', '000004')
# ['000001', '000002', '000004']
```

위 검증은 내부 객체를 사용한 알고리즘 테스트이며, 실제 CLI에 작성자 변경이나 Merge 기능을 추가한 것이 아닙니다.

## 7. 구현 범위 및 검증 결과

- 필수 CLI 기능, DAG, 탐색 알고리즘, 역색인, 삽입 정렬을 구현했습니다.
- 정상·예외 CLI 실행 및 내부 함수 검증을 수행했습니다. 복수 최단 경로, 공통 조상 중복 방지, 복수 작성자 검색·정렬, 날짜 동률 안정 정렬, 재초기화 시 인덱스 초기화 및 해시 유일성을 확인했습니다.
- Python 3.10 문법 검사 및 표준 정렬 API 호출 여부 검사도 통과했습니다. 실제 실행 환경은 Python 3.13.5이며 Python 3.10 런타임에서 별도로 실행한 것은 아닙니다.
- 커밋 메타데이터만 관리하며 실제 파일 변경 추적, 네트워크 통신, 데이터 영속성은 구현하지 않았습니다.
- INIT을 다시 실행하면 기존 커밋과 인덱스는 삭제되며, 프로세스를 종료하면 데이터가 사라집니다.
- 보너스 과제인 Diff, Merge, 복수 정렬 알고리즘 성능 비교는 구현하지 않았습니다.
