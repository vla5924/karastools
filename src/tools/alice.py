from flask import Flask
from flask import request
import json
from datetime import datetime
import os

from karastools.alice.dialog import Dialog

app = Flask(__name__)
dialog = Dialog()


@app.route('/post', methods=['POST'])
def main():
    ## Создаем ответ
    response = {
        'session': request.json['session'],
        'version': request.json['version'],
        'response': {
            'end_session': False
        }
    }
    try:
        now = int(datetime.now().timestamp())
        with app.open_instance_resource(f"request-{now}.json", "w") as f:
            f.write(request.data.decode())
    except:
        pass
    ## Заполняем необходимую информацию
    dialog.handle_dialog(response, request.json)
    return json.dumps(response)


if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    app.run(host='0.0.0.0', port=5924)
