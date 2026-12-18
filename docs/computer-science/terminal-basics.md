---
title: Terminal Basics
---

# Terminal Basics — Shell, Bash aur PowerShell

## 1. Introduction

Production servers pe GUI nahi hota. Tumhara AI app jab cloud me deploy hogi, tum usse sirf
terminal ke through operate karoge — logs dekhna, process restart karna, env vars set karna,
Docker chalana. Isliye terminal tumhara daily tool hai. Is chapter me shell ke core concepts
+ dono OS ke practical commands cover karte hain.

## 2. Why does this exist?

Ek second ki kahani: tumhara FastAPI server crash hua hai production me. GUI se tum sirf
"app down" dekh sakte ho. Terminal se tum 30 seconds me log tail karke reason dhoond sakte
ho (`docker logs --tail 100 api`). Terminal ki speed aur precision hi ise indispensable banati hai.

## 3. Learning objectives

- Shell / terminal / prompt ka concept clear karna
- Filesystem navigation aur file operations — dono OS me
- Pipes aur redirection ka power samajhna
- Process management (find, kill) aur basic networking commands

## 4. Prerequisites

[Computer Fundamentals](computer-fundamentals.md) — process aur filesystem ka basic model.

## 5. Conceptual explanation

**Shell** ek program hai jo tumhare typed commands ko OS ke system calls me translate karta
hai. **Terminal** wo window/app hai jisme shell chalta hai. **Prompt** wo text hai jo tumhe
bata raha hai "shell ready hai, command do" (`$` bash me, `PS C:\>` PowerShell me).

Windows ka default shell **PowerShell** hai (`pwsh` ya `powershell`), Linux/macOS ka **bash**
ya **zsh**. Is book me dono ka parallel support hai — jahan bhi command aaye, dono tabs milenge.

## 6. Internal working

Jab tum `ls | grep ".py" > files.txt` chalate ho:

1. Shell `ls` ko execute karta hai — output stdout par aata hai.
2. Pipe `|` pehle program ka stdout doosre program (`grep`) ke stdin me daalta hai — **bina
   disk par likhe**. Yeh Unix philosophy ka core hai: chhote tools, compose karke bade kaam.
3. Redirection `>` stream ko file me likh deta hai.

Pipes samajh gaye to command-line ka 80% samajh gaye.

## 7. Essential commands — side by side

### Filesystem navigation

=== "Windows PowerShell"

    ```powershell
    Get-Location                  # current directory (alias: pwd)
    Set-Location C:\projects      # (alias: cd)
    Get-ChildItem                 # list files (alias: ls)
    Get-ChildItem -Recurse -Filter "*.py"
    ```

=== "Linux / Bash"

    ```bash
    pwd                           # current directory
    cd ~/projects                 # change directory
    ls -lah                       # list with sizes, hidden files
    find . -name "*.py"           # recursive search
    ```

### File operations

=== "Windows PowerShell"

    ```powershell
    New-Item -ItemType Directory -Name src
    Copy-Item app.py backup.py
    Move-Item old.py src/old.py
    Remove-Item backup.py
    Get-Content app.py -TotalCount 10   # head
    Get-Content log.txt -Tail 50        # tail
    ```

=== "Linux / Bash"

    ```bash
    mkdir src
    cp app.py backup.py
    mv old.py src/old.py
    rm backup.py
    head -10 app.py
    tail -50 log.txt
    ```

!!! warning "`rm -rf` ke saath hamesha do baar socho"
    Windows ke `Remove-Item -Recurse` aur Linux ke `rm -rf` destructively powerful hain. Path
    me typo = data gone. Rule: pehle `ls` karke target verify, phir delete.

### Pipes, grep aur search

```bash
# Linux: kisi process ko dhoondo aur uski memory line dekho
ps aux | grep python | head -5

# Count karo kitni ERROR lines aayi aaj ke log me
grep -c "ERROR" app.log

# Error lines ka last 20
grep "ERROR" app.log | tail -20
```

```powershell
# PowerShell equivalent (pipeline objects pass karta hai, text nahi)
Get-Process | Where-Object { $_.Name -like "*python*" } | Select-Object -First 5
Select-String -Path app.log -Pattern "ERROR" | Measure-Object | Select-Object Count
Select-String -Path app.log -Pattern "ERROR" | Select-Object -Last 20
```

**PowerShell ka interesting point:** yeh objects pipe karta hai, plain text nahi — isliye
`Select-Object`, `Sort-Object`, `Measure-Object` jaise cmdlets structured data ke saath kaam
karte hain.

### Environment variables

=== "Windows PowerShell"

    ```powershell
    $env:NVIDIA_MODEL = "meta/llama-3.1-8b-instruct"
    Get-ChildItem env: | Sort-Object Name
    ```

=== "Linux / Bash"

    ```bash
    export NVIDIA_MODEL="meta/llama-3.1-8b-instruct"
    printenv | sort
    echo $NVIDIA_MODEL
    ```

### Process management

=== "Windows PowerShell"

    ```powershell
    Get-Process -Name python
    Stop-Process -Id 12345 -Force
    netstat -ano | findstr :8000    # port kis process ne pakda
    ```

=== "Linux / Bash"

    ```bash
    ps aux | grep python
    kill 12345                      # graceful (SIGTERM)
    kill -9 12345                   # force (SIGKILL) — last option
    lsof -i :8000                   # port kis process ne pakda
    ```

**Port already in use** error ke waqt yeh commands life-saver hain — FastAPI dev me sabse
common situation yahi hai.

### Basic networking commands

=== "Windows PowerShell"

    ```powershell
    Test-NetConnection api.nvidia.com -Port 443
    Invoke-WebRequest https://httpbin.org/get
    Resolve-DnsName build.nvidia.com
    ```

=== "Linux / Bash"

    ```bash
    curl -v https://httpbin.org/get        # HTTP request bhejo, response dekho
    ping build.nvidia.com                  # connectivity check
    nslookup build.nvidia.com              # DNS resolution
    curl -I https://integrate.api.nvidia.com/v1/models   # headers only
    ```

`curl` AI Engineering ka swiss army knife hai — LLM APIs ko bina code likhe test karne ke
liye. [Part 07](../nvidia-nim/nvidia-setup.md) me hum `curl` se pehli NVIDIA call karenge.

## 8. Code demonstration — ek mini script

```bash
#!/usr/bin/env bash
# health_check.sh — server up hai ya nahi, with retry
URL="$1"
for i in 1 2 3 4 5; do
  if curl -sf --max-time 5 "$URL" > /dev/null; then
    echo "UP (attempt $i)"
    exit 0
  fi
  echo "down (attempt $i), 2s wait..."
  sleep 2
done
echo "FAILED after 5 attempts"
exit 1
```

## 9. Line-by-line explanation

- `#!/usr/bin/env bash` — shebang; script ko kis interpreter se chalana hai.
- `curl -sf` — `-s` silent (progress bar nahi), `-f` fail HTTP error par (exit code non-zero).
- `--max-time 5` — hang hone se bachne ke liye timeout. **Timeout dena production habit hai** —
  [Part 14 reliability chapter](../production-ai/reliability-observability.md) me yehi pattern
  LLM calls pe lagao ge.
- `exit 0` / `exit 1` — exit codes; CI scripts isi se success/fail detect karte hain.

## 10. Execution aur 11. Expected output

```bash
chmod +x health_check.sh
./health_check.sh https://httpbin.org/get
```

```text
UP (attempt 1)
```

Down server ke saath: `down (attempt N), 2s wait...` lines repeat hongi, end me `FAILED after
5 attempts`, aur `$?` = `1` milta hai.

## 12. Practical application

- CI/CD pipelines (GitHub Actions) essentially shell scripts hain — jo tum ab samajh rahe ho.
- Production debugging: `tail -f` logs, `lsof -i :PORT`, `ps aux | grep app`.
- Setup automation: ek `setup.sh`/`setup.ps1` project me rakho — onboarding 10 minutes me ho.

## 13. Common mistakes

- **Spaces in paths ko ignore karna** — `"My Project"` ko quote karna zaroori hai, warna shell
  usse do arguments samajhta hai.
- **`sudo` blindly use karna (Linux)** — permission error ka automatic answer nahi hai; pehle
  samjho kya permission issue hai.
- **PowerShell me bash syntax likhna** — `export` PowerShell me kaam nahi karta; `$env:X=` use karo.
- **Long-running command ke bina timeout** — `curl` bina `--max-time` ke hang ho sakta hai.

## 14. Performance aur security

- **Performance:** recursive searches bade trees par slow hoti hain — `find` ko specific
  directory pe scope karo; `grep -r` ke liye `.gitignore`-aware tools (ripgrep) behtar hain.
- **Security:** shell history me secrets mat daalo (`export API_KEY=...` history me save hota
  hai). `.env` files + shell vars, aur clipboard paste with care.

## 15. Exercises

1. Terminal se ek folder structure banao: `atlas-lab/{src,tests,data,logs}` — dono OS ke
   commands use karke (apne OS ke tab se).
2. Kisi log file me `ERROR` lines find karo aur unki count likho.
3. Port 8000 pe kaunsi process chal rahi hai, check karo (pehle koi server chala ke).
4. Upar wala `health_check.sh` apne machine pe chalao.

**Answers (verification signals):** 1 — `Get-ChildItem atlas-lab` tree dikhata hai / `ls -R
atlas-lab`. 2 — `grep -c "ERROR"` ek number deta hai. 3 — `lsof -i :8000` (Linux) ya
`netstat -ano | findstr :8000` (Windows) process id deta hai. 4 — exit code `$?` = 0
(up server ke liye).

## 16. Interview Questions

**Q1. Pipe (`|`) andar kya hota hai?**
*Answer:* Shell pehle process ka stdout doosre process ke stdin se connect karti hai (OS
pipe buffer ke through) — bina intermediate disk file. Data stream hota hai, parallel-ish
processing possible.

**Q2. Ek server "port already in use" error de raha hai — debug approach?**
*Answer:* Port ka owner process dhundo (`lsof -i :8000` / `netstat -ano`), confirm karo ki
kya expected process hai, phir ya purana process kill karo ya apne app ka port change karo.
Root cause aksar previous run ka zombie process hota hai.

**Q3. SIGTERM aur SIGKILL me difference?**
*Answer:* SIGTERM graceful hai — process cleanup (close DB connections, flush logs) kar sakta
hai. SIGKILL immediate hai, cleanup ka chance nahi — data corruption possible, isliye last
resort.

## 17. Quick Revision

- Shell = command interpreter; pipes streams ko compose karte hain.
- PowerShell = objects; bash = text streams — dono ki book me parallel coverage hai.
- Process/port/networking commands = daily production debugging toolkit.
- Timeout aur exit codes = script engineering ke basics.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Terminal Basics">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Unix/Linux shell me ek command ka stdout doosri command ke stdin me bhejne ke liye kya use hota hai?",
        "options": ["Pipe (`|`)", "Semicolon (`;`)", "Hash (`#`)"],
        "answer": 0,
        "explain": "Pipe (`|`) streams stdout of one command into stdin of the next."
      }
    ]
  }
  </script>
</div>

- [Computer Fundamentals](computer-fundamentals.md)
- [Git & GitHub](git-github.md) — terminal ka sabse bada real use

## 19. References

- GNU Coreutils — [gnu.org/software/coreutils](https://www.gnu.org/software/coreutils/manual/) (verified 2026-12-18)
- PowerShell docs — [learn.microsoft.com/powershell](https://learn.microsoft.com/en-us/powershell/) (verified 2026-12-18)
