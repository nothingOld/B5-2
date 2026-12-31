
"""Mini Git의 저장소 및 CLI 기본 기능을 제공한다."""

import dataclasses
import datetime
import shlex


@dataclasses.dataclass
class Commit:
    """커밋의 메타데이터와 부모 커밋의 해시를 저장한다."""

    hash: str
    message: str
    author: str
    timestamp: datetime.datetime
    parents: list[str]


class MiniGit:
    """메모리 기반 저장소와 브랜치 및 커밋을 관리한다."""

    def __init__(self) -> None:
        self.commits: dict[str, Commit] = {}
        self.branches: dict[str, str | None] = {}
        self.head: str | None = None
        self.author: str = ''
        self.commit_counter: int = 0

    def initialize(self, user_name: str) -> None:
        """저장소를 초기화하고 기본 브랜치와 사용자를 설정한다."""
        self.commits.clear()
        self.branches = {'main': None}
        self.head = 'main'
        self.author = user_name
        # 재초기화하더라도 세션 내 커밋 해시의 중복을 방지한다.

    def _require_initialized(self) -> str:
        """저장소 초기화 여부를 확인하고 현재 브랜치를 반환한다."""
        if self.head is None:
            raise ValueError('Repository not initialized')
        return self.head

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

        return commit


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

    if command in ('exit', 'quit'):
        if args:
            raise ValueError('Invalid args')
        return False

    if command not in ('init', 'branch', 'switch', 'commit'):
        raise ValueError(f'Unknown command: {tokens[0]}')

    if len(args) != 1 or not args[0].strip():
        raise ValueError('Invalid args')

    argument = args[0]

    if command == 'init':
        repository.initialize(argument)
        print('Initialized repository.')
        print(f'Current branch: {repository.head}')
        print(f'Current user: {repository.author}')

    elif command == 'branch':
        repository.create_branch(argument)
        print(f'Created branch: {argument}')

    elif command == 'switch':
        repository.switch_branch(argument)
        print(f'Switched to branch: {argument}')

    elif command == 'commit':
        commit = repository.create_commit(argument)
        print(f'[{repository.head} {commit.hash}] {commit.message}')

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
