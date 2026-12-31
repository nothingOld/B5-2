
"""Mini Git의 저장소 관리, 그래프 탐색, 검색 및 CLI 기능을 제공한다."""

import collections
from collections.abc import Callable
import dataclasses
import datetime
import shlex
from typing import TypeVar


T = TypeVar('T')


@dataclasses.dataclass
class Commit:
    """커밋의 메타데이터와 부모 커밋의 해시를 저장한다."""

    hash: str
    message: str
    author: str
    timestamp: datetime.datetime
    parents: list[str]


def insertion_sort(
    items: list[T], key: Callable[[T], str | datetime.datetime]
) -> list[T]:
    """삽입 정렬로 정렬된 새 리스트를 반환한다."""
    result = items.copy()

    for index in range(1, len(result)):
        current = result[index]
        current_key = key(current)
        position = index - 1

        # 같은 값은 이동하지 않아 기존 순서를 유지한다.
        while position >= 0 and key(result[position]) > current_key:
            result[position + 1] = result[position]
            position -= 1

        result[position + 1] = current

    return result


def topological_sort(commits: dict[str, Commit]) -> list[str]:
    """Kahn 알고리즘으로 부모가 자식보다 먼저 나오도록 정렬한다."""
    children: dict[str, list[str]] = {h: [] for h in commits}
    in_degree = {h: len(commit.parents) for h, commit in commits.items()}

    # 부모에서 자식으로 향하는 간선을 구성한다.
    for commit in commits.values():
        for parent in commit.parents:
            children[parent].append(commit.hash)

    queue = collections.deque(h for h in commits if in_degree[h] == 0)
    result: list[str] = []

    while queue:
        current = queue.popleft()
        result.append(current)

        for child in children[current]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                queue.append(child)

    if len(result) != len(commits):
        raise ValueError('Invalid commit graph')

    return result


def find_shortest_path(
    commits: dict[str, Commit], start: str, end: str
) -> list[str]:
    """BFS로 무방향 최단 경로를 찾고, 없으면 빈 리스트를 반환한다."""
    neighbors: dict[str, list[str]] = {h: [] for h in commits}

    # 부모와 자식 양쪽으로 이동할 수 있도록 연결한다.
    for commit in commits.values():
        for parent in commit.parents:
            neighbors[commit.hash].append(parent)
            neighbors[parent].append(commit.hash)

    queue = collections.deque([start])
    previous: dict[str, str | None] = {start: None}

    while queue:
        current = queue.popleft()

        if current == end:
            path: list[str] = []
            node: str | None = end

            # 도착점에서 출발점까지 역추적한 뒤 순서를 뒤집는다.
            while node is not None:
                path.append(node)
                node = previous[node]

            return path[::-1]

        # 최단 경로가 여러 개면 사전순으로 앞선 경로를 선택한다.
        for neighbor in insertion_sort(neighbors[current], key=lambda h: h):
            if neighbor not in previous:
                previous[neighbor] = current
                queue.append(neighbor)

    return []


def find_ancestors(
    commits: dict[str, Commit], commit_hash: str
) -> list[str]:
    """DFS로 특정 커밋의 모든 조상을 중복 없이 탐색한다."""
    stack = commits[commit_hash].parents.copy()
    visited = {commit_hash}
    result: list[str] = []

    while stack:
        current = stack.pop()
        if current in visited:
            continue

        visited.add(current)
        result.append(current)
        stack.extend(commits[current].parents)

    return result


class MiniGit:
    """메모리 기반 저장소와 브랜치 및 커밋을 관리한다."""

    def __init__(self) -> None:
        self.commits: dict[str, Commit] = {}
        self.branches: dict[str, str | None] = {}
        self.head: str | None = None
        self.author: str = ''
        self.commit_counter: int = 0
        self.keyword_index: dict[str, list[str]] = {}
        self.author_index: dict[str, list[str]] = {}

    def initialize(self, user_name: str) -> None:
        """저장소를 초기화하고 기본 브랜치와 사용자를 설정한다."""
        self.commits.clear()
        self.keyword_index.clear()
        self.author_index.clear()
        self.branches = {'main': None}
        self.head = 'main'
        self.author = user_name
        # 재초기화하더라도 세션 내 커밋 해시의 중복을 방지한다.

    def _require_initialized(self) -> str:
        """저장소 초기화 여부를 확인하고 현재 브랜치를 반환한다."""
        if self.head is None:
            raise ValueError('Repository not initialized')
        return self.head

    def _require_commit(self, commit_hash: str) -> None:
        """커밋 해시가 저장소에 존재하는지 확인한다."""
        if commit_hash not in self.commits:
            raise ValueError(f'Unknown commit: {commit_hash}')

    def create_branch(self, branch_name: str) -> None:
        """현재 브랜치의 마지막 커밋을 가리키는 브랜치를 생성한다."""
        current_branch = self._require_initialized()
        if branch_name in self.branches:
            raise ValueError(f'Branch already exists: {branch_name}')

        self.branches[branch_name] = self.branches[current_branch]

    def switch_branch(self, branch_name: str) -> None:
        """HEAD가 지정한 브랜치를 가리키도록 변경한다."""
        self._require_initialized()
        if branch_name not in self.branches:
            raise ValueError(f'Unknown branch: {branch_name}')

        self.head = branch_name

    def create_commit(self, message: str) -> Commit:
        """현재 브랜치의 마지막 커밋을 부모로 새 커밋을 생성한다."""
        current_branch = self._require_initialized()
        parent_hash = self.branches[current_branch]

        self.commit_counter += 1
        commit_hash = f'{self.commit_counter:06d}'
        commit = Commit(
            hash=commit_hash,
            message=message,
            author=self.author,
            timestamp=datetime.datetime.now(),
            parents=[parent_hash] if parent_hash is not None else [],
        )

        self.commits[commit_hash] = commit
        self.branches[current_branch] = commit_hash
        self._index_commit(commit)
        return commit

    def _index_commit(self, commit: Commit) -> None:
        """커밋의 키워드와 작성자 역색인을 갱신한다."""
        # 같은 키워드가 반복되어도 커밋 해시는 한 번만 등록한다.
        for keyword in dict.fromkeys(commit.message.lower().split()):
            self.keyword_index.setdefault(keyword, []).append(commit.hash)

        self.author_index.setdefault(commit.author, []).append(commit.hash)

    def search_by_keyword(self, keyword: str) -> list[Commit]:
        """역색인에서 키워드 또는 연속된 검색 문구를 조회한다."""
        self._require_initialized()
        tokens = keyword.lower().split()
        if not tokens:
            raise ValueError('Invalid args')

        hashes = self.keyword_index.get(tokens[0], [])
        if len(tokens) == 1:
            return [self.commits[h] for h in hashes]

        # 모든 검색 토큰을 포함하는 커밋만 후보로 선택한다.
        candidates = set(hashes)
        for token in tokens[1:]:
            candidates.intersection_update(self.keyword_index.get(token, []))
            if not candidates:
                return []

        # 후보 메시지에서 토큰이 연속해서 나타나는지 확인한다.
        result: list[Commit] = []
        for commit_hash in hashes:
            if commit_hash not in candidates:
                continue
            commit = self.commits[commit_hash]
            words = commit.message.lower().split()
            for index in range(len(words) - len(tokens) + 1):
                if words[index:index + len(tokens)] == tokens:
                    result.append(commit)
                    break

        return result

    def search_by_author(self, author: str) -> list[Commit]:
        """작성자 역색인에서 이름이 일치하는 커밋을 반환한다."""
        self._require_initialized()
        return [self.commits[h] for h in self.author_index.get(author, [])]

    def get_log(self, sort_by: str | None = None) -> list[Commit]:
        """기본 위상 정렬 또는 지정한 기준으로 커밋을 반환한다."""
        self._require_initialized()
        commits = [self.commits[h] for h in topological_sort(self.commits)]

        if sort_by == 'date':
            return insertion_sort(commits, key=lambda c: c.timestamp)
        if sort_by == 'author':
            return insertion_sort(commits, key=lambda c: c.author)
        if sort_by is not None:
            raise ValueError('Invalid args')

        return commits

    def get_path(self, start: str, end: str) -> list[str]:
        """두 커밋 사이의 최단 경로를 반환한다."""
        self._require_initialized()
        self._require_commit(start)
        self._require_commit(end)
        return find_shortest_path(self.commits, start, end)

    def get_ancestors(self, commit_hash: str) -> list[Commit]:
        """지정한 커밋의 모든 조상 커밋을 반환한다."""
        self._require_initialized()
        self._require_commit(commit_hash)
        return [self.commits[h] for h in find_ancestors(
            self.commits, commit_hash
        )]


def print_commits(commits: list[Commit], empty_message: str) -> None:
    """커밋 목록의 메타데이터를 출력한다."""
    if not commits:
        print(empty_message)
        return

    for commit in commits:
        timestamp = commit.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        print(f'commit {commit.hash} ({commit.author}, {timestamp})')
        print(commit.message)


def execute_command(repository: MiniGit, line: str) -> bool:
    """입력 명령을 실행하고 REPL의 계속 여부를 반환한다."""
    try:
        tokens = shlex.split(line)
    except ValueError as error:
        raise ValueError('Invalid args') from error

    if not tokens:
        return True

    command = tokens[0].lower()
    args = tokens[1:]
    argument_counts = {
        'init': 1,
        'branch': 1,
        'switch': 1,
        'commit': 1,
        'log': 0,
        'search': 1,
        'path': 2,
        'ancestors': 1,
        'exit': 0,
        'quit': 0,
    }

    if command not in argument_counts:
        raise ValueError(f'Unknown command: {tokens[0]}')

    if any(not arg.strip() for arg in args):
        raise ValueError('Invalid args')

    # LOG는 인자가 없거나 지정된 정렬 옵션 하나만 허용한다.
    if command == 'log':
        if args and args not in (['--sort-by=date'], ['--sort-by=author']):
            raise ValueError('Invalid args')
    elif len(args) != argument_counts[command]:
        raise ValueError('Invalid args')

    if command in ('exit', 'quit'):
        return False

    if command == 'init':
        repository.initialize(args[0])
        print('Initialized repository.')
        print(f'Current branch: {repository.head}')
        print(f'Current user: {repository.author}')
    elif command == 'branch':
        repository.create_branch(args[0])
        print(f'Created branch: {args[0]}')
    elif command == 'switch':
        repository.switch_branch(args[0])
        print(f'Switched to branch: {args[0]}')
    elif command == 'commit':
        commit = repository.create_commit(args[0])
        print(f'[{repository.head} {commit.hash}] {commit.message}')
    elif command == 'log':
        sort_by = args[0].split('=', 1)[1] if args else None
        print_commits(repository.get_log(sort_by), 'No commits')
    elif command == 'search':
        argument = args[0]
        if argument.startswith('--author='):
            author = argument.split('=', 1)[1]
            if not author.strip():
                raise ValueError('Invalid args')
            commits = repository.search_by_author(author)
        elif argument.startswith('--'):
            raise ValueError('Invalid args')
        else:
            commits = repository.search_by_keyword(argument)
        if commits:
            print(f'Found {len(commits)} commit(s):')
        print_commits(commits, 'No commits found')
    elif command == 'path':
        path = repository.get_path(args[0], args[1])
        print(f'Path: {" -> ".join(path)}' if path else 'No path')
    elif command == 'ancestors':
        print_commits(repository.get_ancestors(args[0]), 'No ancestors')

    return True


def main() -> None:
    """명령어 입력, 실행, 결과 출력을 반복한다."""
    repository = MiniGit()

    while True:
        try:
            line = input('mini-git> ')

            if not execute_command(repository, line):
                break
        except ValueError as error:
            print(error)
        except (EOFError, KeyboardInterrupt):
            print()
            break


if __name__ == '__main__':
    main()
