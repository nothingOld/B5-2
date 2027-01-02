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

### 3.1. 허용 인자 및 실패 조건

| 명령 | 허용 인자 | 주요 실패 조건 및 메시지 |
| --- | --- | --- |
| INIT | 비어 있지 않은 사용자명 1개 | 누락·빈 문자열·복수 인자: `Invalid args` |
| BRANCH | 브랜치명 1개 | 초기화 전: `Repository not initialized`; 중복 이름: `Branch already exists: <name>` |
| SWITCH | 브랜치명 1개 | 초기화 전: `Repository not initialized`; 존재하지 않는 이름: `Unknown branch: <name>` |
| COMMIT | 메시지 1개 | 초기화 전: `Repository not initialized`; 누락·공백 메시지: `Invalid args`; 방어적 중복 검사 실패: `Duplicate commit hash: <hash>` |
| LOG | 인자 없음 또는 `--sort-by=date`, `--sort-by=author` 중 하나 | 다른 옵션, 복수 옵션, 추가 인자: `Invalid args` |
| PATH | 커밋 해시 2개 | 존재하지 않는 해시: `Unknown commit: <hash>`; 두 해시가 존재하지만 경로가 없으면 `No path` |
| ANCESTORS | 커밋 해시 1개 | 존재하지 않는 해시: `Unknown commit: <hash>` |
| SEARCH | 키워드 1개 또는 `--author=<name>` 1개 | 빈 작성자, 알 수 없는 옵션, 추가 인자: `Invalid args`; 일치 결과 없음: `No commits found` |
| exit / quit | 인자 없음 | 추가 인자: `Invalid args` |

INIT 및 종료 명령을 제외한 저장소 관련 명령은 초기화가 필요합니다. 인자 개수 오류, 공백뿐인 인자, 닫히지 않은 따옴표는 공통으로 `Invalid args`를 출력합니다. 등록되지 않은 명령은 `Unknown command: <command>`를 출력합니다.
`LOG --sort-by=date --sort-by=author`, `SEARCH login --author=Alice`, `SEARCH --author Alice` 등 옵션 조합 또는 명세와 다른 표기는 허용하지 않습니다. `SEARCH "login feature"`와 `SEARCH --author="Alice Kim"`은 따옴표로 묶인 단일 인자이므로 허용합니다.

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

#### INIT 상태 전환과 HEAD 갱신 규칙

1. 프로그램 시작 시 `commits`, `branches`, 두 역색인은 비어 있고 `head=None`, 카운터는 0입니다.
2. CLI가 사용자명 1개를 검증한 뒤 INIT이 커밋 및 역색인을 비웁니다.
3. `branches={'main': None}`으로 초기화합니다. `None`은 아직 브랜치에 커밋이 없다는 의미입니다.
4. `head='main'`과 현재 작성자를 설정합니다. 재초기화에서도 해시 카운터는 유지합니다.
5. `BRANCH`는 현재 브랜치가 가리키는 해시를 새 브랜치에 복사하며 HEAD를 변경하지 않습니다. `SWITCH`는 HEAD만 변경합니다. `COMMIT`은 현재 브랜치의 기존 끝 커밋을 부모로 기록한 뒤 현재 브랜치 포인터만 새 커밋으로 갱신합니다. 다른 브랜치나 기존 커밋의 부모 관계는 바꾸지 않습니다.

#### DAG와 이력 불변성

새 커밋은 생성 시점에 이미 존재하는 커밋을 부모로 참조하고, 정상 CLI 명령은 기존 커밋의 메타데이터나 부모 목록을 수정하지 않습니다. 따라서 부모를 거슬러 올라갈수록 먼저 생성된 커밋에 도달하며 자기 자신으로 돌아오는 순환이 생기지 않습니다. 분기하더라도 기존 커밋을 변경하지 않고 참조만 공유하므로 과거 이력과 공통 조상을 유지할 수 있고, 부모 우선 위상 정렬과 유한한 조상 탐색이 가능합니다. 순환이 있다면 어느 커밋이 먼저인지 모순되어 이러한 이력 해석이 불가능합니다.
DAG는 순환이 없다는 구조적 조건이지 데이터의 물리적 불변성을 자체적으로 보장하지는 않습니다. 이 구현은 CLI에서 기존 이력을 수정하지 않는 정책으로 이를 유지합니다. 내부 Python 객체는 변경 가능하며, INIT 및 프로세스 종료 시에는 저장소가 초기화됩니다. 실제 Git과 같은 영속적·내용 주소 기반 무결성 검증은 구현하지 않습니다.

#### 해시 유일성 및 충돌 처리

커밋 ID는 `commit_counter`를 1씩 증가시킨 뒤 `f'{self.commit_counter:06d}'`로 생성합니다. 6자리는 최소 표시 폭이므로 999999 다음에도 1000000으로 증가하며 값이 순환하지 않습니다. INIT 시에도 카운터를 유지하기 때문에 정상적인 단일 프로세스·순차 실행에서는 이미 발급한 ID를 재사용하지 않아 커밋 ID 충돌을 구조적으로 예방합니다.
`create_commit()`은 저장 직전에 `commit_hash in self.commits`를 검사하는 방어 코드도 포함합니다. 내부 상태를 비정상적으로 변경하여 현재 저장소의 기존 ID와 중복되면 `Duplicate commit hash: <hash>`를 발생시키고 기존 커밋, 브랜치 포인터 및 역색인을 덮어쓰지 않습니다. 이 방어 검사는 현재 저장소를 대상으로 하며, 재초기화로 삭제된 ID의 재사용 방지는 카운터를 유지하는 정상 실행 규칙에 의존합니다. 별도의 충돌 재시도나 난수 생성은 필요하지 않습니다.
커밋 ID 중복과 Python 딕셔너리의 내부 해시 충돌은 다른 개념입니다. 서로 다른 문자열 키의 내부 해시값이 같더라도 Python 딕셔너리가 키 비교 등을 통해 충돌을 처리하므로 서로 다른 ID가 동일한 커밋으로 취급되지 않습니다. 조회는 평균 O(1)입니다.

#### 증가 카운터와 난수 해시의 테스트 영향

| 비교 항목 | 증가 카운터 (현재 방식) | 난수 기반 ID |
| --- | --- | --- |
| 유일성 | 세션 내 단조 증가로 보장 | 유한한 ID 공간에서 충돌 가능, 중복 검사 및 재생성 필요 |
| 재현성 | 새 프로세스에서 같은 명령 순서면 동일 ID | 일반적으로 실행마다 달라짐 |
| CLI 시연 및 테스트 | 예상 ID를 고정해 PATH, ANCESTORS 결과를 비교 가능 | 생성 ID를 캡처하여 사용하거나 테스트용 난수 생성기 고정 필요 |
| 사전순 PATH 동률 | 동일 데이터 생성 순서면 동일 ID와 동률 결과 | ID가 달라지면 같은 그래프의 동률 경로 선택 결과가 달라질 수 있음 |
| 적용 범위 | 단일 세션의 단순한 메타데이터 관리 | 분산 ID 생성 등에 활용 가능하나 유일성 보장 방식 별도 필요 |

예를 들어 새 프로세스에서 첫 커밋과 두 번째 커밋은 항상 `000001`, `000002`입니다. 난수 ID는 예상값을 고정하기 어렵기 때문에 결과를 캡처하거나 고정된 난수 시드·테스트 대역을 사용하고, 의도적인 충돌 테스트도 수행해야 합니다. 카운터가 일정하더라도 timestamp는 실제 실행 시간에 따라 달라집니다. 현재 ID는 커밋 내용의 암호학적 해시가 아니며 다른 실행 세션 사이의 전역 유일성이나 내용 무결성을 보장하지 않습니다. 이번 미션은 세션 내 유일성만 요구하므로 단순하고 재현 가능한 증가 카운터를 선택했습니다.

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
기본 LOG는 현재 브랜치뿐 아니라 저장소 전체를 조회합니다. 진입 차수가 0인 초기 커밋은 딕셔너리 등록 순서대로 큐에 넣고, 자식 목록도 커밋 등록 순서대로 구성합니다. 이후 부모 처리가 완료되어 준비된 커밋을 FIFO 큐에 추가합니다. 여러 커밋이 동시에 출력 가능하면 큐에 먼저 들어온 커밋이 먼저 출력되며 main이나 feature에 별도의 우선순위를 주지 않습니다. 기본 LOG는 시간 정렬이 아니라 부모 우선 순서입니다.

### 4.3. BFS — PATH

`find_shortest_path()`는 커밋과 부모의 연결을 무방향 인접 리스트로 구성합니다. FIFO 큐를 사용하여 출발점에서 가까운 커밋부터 탐색하므로 간선 수가 가장 적은 경로를 찾을 수 있습니다.
이웃 커밋을 삽입 정렬로 해시 사전순 정렬하여 최단 경로가 여러 개이면 사전순으로 앞선 경로를 선택합니다. 구체적으로 `find_shortest_path()`의 이웃 반복 직전에 `insertion_sort(neighbors[current], key=lambda h: h)`를 적용합니다. FIFO 큐는 거리 순서를 보장하고 같은 거리에서는 사전순으로 앞선 경로의 이웃이 먼저 등록되므로, `visit_once()`로 최초 발견 시점의 이전 노드를 고정하면 현재 숫자형 해시를 `hash1->hash2->...`로 연결했을 때 사전순으로 가장 작은 최단 경로가 선택됩니다. 예를 들어 `000001->000002->000004`가 `000001->000003->000004`보다 앞섭니다. 이전 노드를 기록해 도착점에서 출발점까지 역추적합니다. 연결되지 않았다면 `No path`를 출력합니다.

### 4.4. DFS — ANCESTORS

`find_ancestors()`는 리스트를 스택으로 사용하여 부모 방향으로 탐색합니다. 방문한 커밋은 집합(set)에 저장해 공통 조상을 중복 출력하지 않습니다. 자기 자신은 결과에서 제외합니다. 출력은 DFS 최초 방문 순서입니다. 부모 목록을 원래 순서대로 스택에 넣으므로 LIFO 특성상 마지막에 등록된 부모부터 방문하고, 그 조상을 먼저 탐색합니다. 이미 방문한 공통 조상은 건너뜁니다. 별도의 해시순 또는 날짜순 정렬을 적용하지 않습니다.

#### 그래프 탐색 공통화

`build_adjacency()`는 커밋과 부모의 연결을 한 곳에서 구성하는 공통 헬퍼입니다. LOG는 `children`, PATH는 `undirected`, ANCESTORS는 `parents` 방향을 전달해 각 알고리즘에 필요한 이웃 목록을 재사용합니다. `visit_once()`는 방문 집합 조회 및 등록을 공통 처리합니다. BFS는 큐에 넣을 때, DFS는 스택에서 꺼낼 때 호출하여 각각 최초 경로 기록 및 중복 조상 방지에 사용합니다. Kahn 위상 정렬은 방문 여부 대신 진입 차수를 관리하므로 이 방문 헬퍼를 억지로 적용하지 않습니다. 공통 그래프 구성과 방문 관리는 재사용하고 큐·스택·진입 차수 등 서로 다른 알고리즘의 핵심 로직은 독립 함수로 유지합니다.

### 4.5. 역색인 — SEARCH

`_index_commit()`은 커밋 생성 시 메시지를 `lower().split()`으로 정규화하고 키워드별 및 작성자별 해시 목록을 갱신합니다. 동일 커밋의 반복 키워드는 `dict.fromkeys()`로 중복을 제거하여 한 번만 등록합니다. `lower()`는 대소문자를 통일하고 `split()`은 연속 공백, 탭 등 공백 문자를 구분자로 처리합니다. 구두점 제거 또는 형태소 분석은 하지 않으므로 `login`과 `login,`은 서로 다른 토큰입니다. 작성자 이름은 원문 그대로 등록하여 대소문자를 구분합니다.

| 키워드 | 커밋 해시 목록 예시 |
| --- | --- |
| login | 000002, 000004 |
| payment | 000003 |
| feature | 000002, 000003, 000004 |

`search login`은 모든 커밋을 순회하지 않고 `keyword_index['login']`에 해당하는 해시 목록을 조회합니다. 공백을 포함한 검색은 각 토큰의 해시 목록 교집합을 구하고 후보 메시지에서 연속된 토큰이 일치하는지 확인합니다. 부분 문자열 검색은 지원하지 않습니다.
작성자 검색은 `author_index`를 사용합니다.

### 4.6. 삽입 정렬 — LOG 정렬 옵션 및 PATH

`insertion_sort()`는 앞쪽의 정렬된 영역에서 현재 원소가 들어갈 위치를 찾아 삽입하는 방식입니다. 비교 기준을 전달받아 날짜, 작성자, 해시를 정렬할 수 있습니다. 날짜는 문자열 출력값이 아니라 실제 `datetime` 객체를 비교해 생성 시각을 기준으로 정렬하고, 작성자는 `author` 문자열 자체를 비교해 이름 사전순으로 정렬합니다. PATH에서는 해시 문자열을 비교하여 명세의 사전순 동률 규칙을 적용합니다. 비교키만 전달하도록 설계해 동일한 알고리즘을 세 용도에 재사용합니다.
비교 기준값이 더 큰 원소만 이동시키므로 동률일 때 기존 순서를 유지하는 안정 정렬입니다. 원본 리스트를 복사하여 정렬하며 Python의 `sorted()`와 `list.sort()`는 사용하지 않습니다.

날짜 오름차순 및 작성자 사전순 정렬에서 비교키가 같으면 입력인 기본 위상 정렬의 순서를 유지합니다. 화면에 초 단위로 동일하게 표시되는 시각도 내부 datetime의 마이크로초 값이 다르면 동률이 아닙니다.

기본 LOG는 위상 순서를 보장하지만 `--sort-by` 옵션은 날짜 또는 작성자 기준을 우선합니다. 옵션 결과가 모든 경우에 위상 순서를 보장하는 것은 아닙니다.

## 5. 시간복잡도

V는 커밋 수, E는 부모 연결 수, N은 정렬 대상 수, K는 검색 결과 수, d(v)는 커밋 v의 무방향 이웃 수입니다. 문자열 비교·해시 비용과 출력 비용은 별도로 고려합니다.

| 기능 | 시간복잡도 |
| --- | --- |
| 커밋·브랜치 해시맵 조회 | 평균 O(1) |
| 위상 정렬 | O(V + E) |
| BFS 자체 | O(V + E) |
| PATH 전체 (이웃 삽입 정렬 포함) | 최악 O(V + E + Σ d(v)²) |
| DFS 조상 탐색 (공통 인접 리스트 구성 포함) | O(V + E) |
| 단일 키워드·작성자 검색 | 평균 O(1 + K), 검색어 처리 비용 제외 |
| 삽입 정렬 | 최선 O(N), 평균·최악 O(N²) |
| LOG 정렬 옵션 | 최악 O(V + E + V²) |

삽입 정렬 자체의 제자리 이동은 상수 공간을 사용하지만, 이 구현은 원본 보호를 위해 리스트를 복사하므로 추가 공간 O(N)을 사용합니다. 복수 키워드 검색은 인덱스 목록의 교집합 비용과 후보 메시지의 연속 토큰 비교 비용이 추가됩니다.

### 5.1. 복수 키워드 검색 비용

검색 토큰 수를 Q, 각 토큰의 해시 목록 길이를 P_i, 교집합 후보 수를 C, 후보 메시지의 토큰 수를 M_j라고 합니다. 집합 연산을 평균 상수 시간 해시 조회 기준으로 보면 인덱스 목록 처리 비용은 O(Q + Σ P_i), 첫 목록의 등록 순서를 유지하는 추가 순회는 O(P_1)이며, 이는 앞 비용에 포함됩니다. 후보 메시지의 토큰 슬라이싱과 연속 문구 비교는 최악 O(Σ (M_j × Q))입니다. 따라서 검색어와 메시지의 문자열 분리·정규화 비용 및 출력 비용을 제외하면 전체 시간의 상한은 O(Q + Σ P_i + Σ (M_j × Q))입니다. 드문 단어가 포함되면 후보 수가 줄어들지만 모든 메시지에 공통 단어가 있으면 많은 후보를 확인해야 합니다.

### 5.2. 데이터 규모 증가 시 병목 예측 및 개선 전략

아래는 현재 시간복잡도를 바탕으로 한 이론적 예측이며, 대용량 벤치마크를 실제로 수행한 결과는 아닙니다. 개선안은 향후 확장 방향으로 이번 미션에서는 구현하지 않습니다.

| 병목 대상 | 규모 증가에 따른 영향 | 개선 전략 |
| --- | --- | --- |
| LOG 날짜/작성자 정렬 | 삽입 정렬 평균·최악 O(V²). 역순에 가까운 10만 건이면 약 50억 회 원소 이동 가능 | 직접 구현한 안정 병합 정렬로 교체하면 최악 O(V log V), 추가 공간 O(V) |
| PATH 이웃 정렬 | 한 부모에 브랜치가 집중되면 이웃 차수 d의 삽입 정렬 최악 O(d²); 매 조회 시 인접 리스트 재구성 | 커밋 생성 시 부모·자식 인접 리스트를 갱신하고 필요 시 정렬 결과를 캐시하거나 직접 구현한 O(d log d) 정렬 사용 |
| LOG 및 ANCESTORS 그래프 구성 | 매 조회 시 전체 V개 커밋과 E개 간선을 순회하며 O(V+E) 비용 발생. 현재 공통화된 DFS도 전체 인접 리스트를 만든 후 조상만 탐색 | 갱신 가능한 인접 리스트를 유지하거나 DFS는 이미 저장된 부모 목록을 직접 참조하는 지연 접근 구조 적용 |
| 다중 키워드 검색 | 빈출 단어의 긴 게시 목록과 문구 검증이 병목 | 짧은 게시 목록부터 교집합을 계산하고 결과 순서를 별도로 복원; 위치 정보를 저장하는 역색인으로 연속 문구 검사 개선 |
| 메모리 사용량 | 커밋, 부모 관계, 역색인 해시 목록이 모두 메모리에 누적 | 필요 시 디스크 기반 저장, 인덱스 압축, 페이지 단위 조회 적용 |

현재 탐색용 인접 리스트 및 방문·이전 노드 자료구조의 추가 공간은 O(V+E) 상한입니다. 위상 정렬과 BFS 자체는 O(V+E)이지만 반복적인 그래프 재구성과 삽입 정렬 비용을 포함해 판단해야 합니다. 실제 병목은 커밋 수, 브랜치 분포, 메시지 길이, 조회 빈도에 따라 달라집니다.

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

### 6.6. 해시 충돌 방어 및 재초기화 검증 (필요 시)

Python 대화형 인터프리터에서 별도 테스트 저장소를 생성합니다. 카운터의 강제 변경은 충돌 방어 검사를 검증하기 위한 내부 테스트일 뿐 정상 CLI에서는 할 수 없습니다.

```python
from main import MiniGit

repo = MiniGit()
repo.initialize('Alice')
first = repo.create_commit('First')
assert first.hash == '000001'
repo.commit_counter = 0
try:
    repo.create_commit('Collision test')
except ValueError as error:
    print(error)  # Duplicate commit hash: 000001

assert repo.commits['000001'] is first
assert repo.branches['main'] == '000001'
assert repo.search_by_keyword('Collision') == []
repo.initialize('Bob')
assert repo.commits == {} and repo.keyword_index == {} and repo.author_index == {}
assert repo.create_commit('Second').hash == '000002'
```

## 7. 구현 범위 및 검증 결과

- 필수 CLI 기능, DAG, 탐색 알고리즘, 역색인, 삽입 정렬을 구현했습니다.
- 정상·예외 CLI 실행 및 내부 함수 검증을 수행했습니다. 복수 최단 경로, 공통 조상 중복 방지, 복수 작성자 검색·정렬, 날짜 동률 안정 정렬, 재초기화 시 인덱스 초기화 및 해시 유일성을 확인했습니다. 사전평가 보완 과정에서 탐색 헬퍼 공통화, 해시 중복 방어 검사 및 기존 CLI 동작의 회귀 검증도 수행했습니다.
- Python 3.10 문법 검사 및 표준 정렬 API 호출 여부 검사도 통과했습니다. 실제 실행 환경은 Python 3.13.5이며 Python 3.10 런타임에서 별도로 실행한 것은 아닙니다.
- 커밋 메타데이터만 관리하며 실제 파일 변경 추적, 네트워크 통신, 데이터 영속성은 구현하지 않았습니다.
- INIT을 다시 실행하면 기존 커밋과 인덱스는 삭제되며, 프로세스를 종료하면 데이터가 사라집니다.
- 보너스 과제인 Diff, Merge, 복수 정렬 알고리즘 성능 비교는 구현하지 않았습니다.

## 8. 평가 문항별 시연 순서 (Q1~Q20)

### 실행 준비

프로젝트 폴더에서 아래 명령으로 **새 프로그램**을 시작합니다. Python 3.10 이상이 필요합니다. 이 프로젝트에서 확인한 실행 명령은 다음과 같습니다.

```bash
python3.12 main.py
```

Q1~Q6은 같은 `mini-git>` 창에서 순서대로 입력합니다. 중간에 `init`을 다시 실행하면 이력은 지워지고 번호는 계속 증가합니다. 처음부터 다시 시연하려면 `quit`으로 종료하고 프로그램을 새로 실행합니다.

### Q1. 저장소 초기화와 작성자 확인

```text
init "Alice Kim"
switch main
log
branch empty
commit "Initial commit"
log
```

- 초기 브랜치는 `main`이고 첫 로그는 `No commits`입니다.
- 첫 커밋의 출력은 `[main 000001] Initial commit`이며 로그에 작성자 `Alice Kim`이 표시됩니다.
- Q4에서 독립된 이력을 만들기 위해 **첫 커밋 전에** `empty`를 만듭니다. 브랜치를 생성해도 HEAD는 그대로입니다.

### Q2. 브랜치 전환과 커밋 반영

```text
branch feature
switch feature
commit "Add login feature"
switch main
commit "Add payment feature"
commit "Update login feature"
```

커밋 출력의 대괄호에서 브랜치와 번호를 확인합니다. `feature`에서 한 번, `main`에서 두 번 커밋합니다.

```text
000001
├── 000002             (feature)
└── 000003 ── 000004   (main, HEAD)
```

### Q3. 부모 우선 로그

```text
log
```

예상 순서는 `000001 → 000002 → 000003 → 000004`입니다. 공통 부모 000001은 두 자식보다 먼저, 000003은 000004보다 먼저 나옵니다.

### Q4. 최단 경로와 연결되지 않은 커밋

```text
path 000002 000003
path 000002 000004
path 000001 000001
switch empty
commit "Independent root commit"
path 000001 000005
switch main
```

네 번의 경로 조회 결과를 순서대로 확인합니다.

```text
Path: 000002 -> 000001 -> 000003
Path: 000002 -> 000001 -> 000003 -> 000004
Path: 000001
No path
```

첫 결과가 `000002 -> 000003`이면 `ancestors 000003`을 실행합니다. 000002가 조상으로 나오면 Q2에서 의도한 분기와 다릅니다. 000003을 만들기 직전에 `switch main`이 성공했는지 확인합니다.

### Q5. 전체 조상과 루트 확인

```text
ancestors 000004
ancestors 000002
ancestors 000001
```

000004의 조상은 000003과 000001 순서로 나오고, 000002의 조상은 000001 하나입니다. 루트 000001에서는 `No ancestors`가 나옵니다.

### Q6. 키워드 검색, 작성자 검색, 정렬

```text
search LOGIN
search "login feature"
search database
search --author="Alice Kim"
search --author=Bob
log --sort-by=date
log --sort-by=author
```

| 확인 대상 | 예상 결과 |
| --- | --- |
| 대문자 키워드와 연속 문구 | 각각 000002, 000004 두 건 |
| database와 Bob | 각각 `No commits found` |
| Alice Kim | Q4의 독립 커밋까지 총 5건 |
| 날짜 정렬 | 생성 시각 오름차순 |
| 작성자 정렬 | 모두 같은 작성자이므로 기본 로그 순서 유지 |

서로 다른 작성자의 정렬 순서는 6.5절의 Python 예제로 확인합니다.

### Q7~Q20. 설명할 때 함께 보여 줄 코드와 명령어

아래 표의 Mini Git 명령은 Q6까지 실행한 상태에서 사용합니다. Python 예제는 별도 터미널에서 `python3.12`를 실행한 뒤 입력합니다. 설명만 필요한 문항은 해당 절이나 함수를 열어 보여 줍니다.

| 문항 | 시연 명령 또는 참고 위치 | 확인할 내용 |
| --- | --- | --- |
| Q7. 저장소 구조 | 아래 Python 예제 | 커밋 저장소, 브랜치별 마지막 해시, HEAD, 작성자를 구분합니다. |
| Q8. 해시 조회와 충돌 | 아래 예제와 6.6절 | 해시로 커밋을 조회하고 중복 시 기존 커밋을 보존합니다. |
| Q9. 역색인 갱신 | 아래 Python 예제 | 커밋 직후 두 색인이 갱신되고 같은 단어는 한 번만 등록됩니다. |
| Q10. 탐색 공통화 | 4.4절의 탐색 공통화, `build_adjacency`, `visit_once` | 세 탐색의 인접 리스트 방향과 BFS·DFS의 중복 방문 방지를 설명합니다. |
| Q11. 문서화 | 아래 Python 예제의 `help` | 함수 목적, 인자, 반환값, 예외를 확인합니다. |
| Q12. DAG와 사이클 | 4.1절, `topological_sort` | 사이클이 있으면 모든 커밋을 출력할 수 없어 `Invalid commit graph`가 발생합니다. |
| Q13. 위상 정렬 | `log` | 독립 루트 000005도 포함됩니다. 모든 부모가 자식보다 먼저 나오는지 봅니다. |
| Q14. 무방향 BFS | `path 000004 000002` | 000004 → 000003 → 000001 → 000002로 부모와 자식 방향을 모두 이동합니다. |
| Q15. 삽입 정렬 | 6.5절의 작성자 정렬 | Alice의 두 커밋이 000002, 000003 순서를 유지합니다. 평균·최악 시간은 O(n²)입니다. |
| Q16. 역색인 조회 | `search login`과 4.5절 | 키워드로 찾은 해시 목록에서 두 커밋만 조회합니다. |
| Q17. 규모가 10배일 때 | 5.2절 | 삽입 정렬과 인접 리스트 재구성의 비용 및 개선 방법을 설명합니다. |
| Q18. 부모 방향만 허용할 때 | `path 000001 000004` | 현재는 000003을 거쳐 도달합니다. BFS에서 부모 목록만 사용하면 자식으로 갈 수 없어 경로가 사라집니다. |
| Q19. 작성자 정렬과 부모 우선 조건 | 6.5절의 `repo` 생성 후 아래 비교 실행 | 현재 정렬과 진입 차수가 0인 후보 중 작성자순으로 선택하는 방법을 비교합니다. |
| Q20. 카운터와 난수 해시 | 6.6절과 4.1절 | 재초기화 후에도 카운터는 증가합니다. 난수 방식에서는 실제 발급된 해시를 읽어 경로 테스트에 사용합니다. |

#### Q7~Q9, Q11. Python에서 내부 상태 확인

```python
from main import MiniGit, topological_sort
demo = MiniGit()
demo.initialize("Alice")
print(demo.keyword_index, demo.author_index)  # {} {}
first = demo.create_commit("Login login")
print(demo.branches, demo.head, demo.author)  # {'main': '000001'} main Alice
print(demo.commits[first.hash].message)      # Login login
print(demo.keyword_index)                    # {'login': ['000001']}
print(demo.author_index)                     # {'Alice': ['000001']}
help(topological_sort)
```

#### Q19. Python에서 기본 로그와 작성자순 로그 비교

6.5절의 Zoe와 Alice 예제를 실행한 직후 같은 Python 창에서 입력합니다.

```python
print([c.hash for c in repo.get_log()])          # ['000001', '000002', '000003']
print([c.hash for c in repo.get_log('author')])  # ['000002', '000003', '000001']
```

현재 작성자순 로그에서는 Alice의 커밋이 부모인 Zoe의 커밋보다 먼저 나옵니다. 부모 우선 조건을 추가하면 이 예제에서는 000001부터 출력해야 합니다.
