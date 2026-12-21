import csv

school, class_num = map(int, input().split())
participants = []
with open('rez.csv', encoding='utf-8-sig', newline='') as file:
    reader = csv.DictReader(file)
    for row in reader:
        login = row['login'].split('-')
        if int(login[2]) == school and int(login[3]) == class_num:
            name = row['user_name'].split()
            surname = name[-2]
            score = int(row['Score'])
            participants.append((score, surname))
participants.sort(reverse=True)
for score, surname in participants:
    print(surname, score)
