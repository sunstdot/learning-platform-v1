"""与平台原有26课编号一致的补充实验；复用同一个GPT实现。"""
import argparse
import json
from pathlib import Path

import torch
from torch import nn

from course import Experiment, EXPERIMENTS, ROOT, SEED

CATALOG = json.loads((Path(__file__).with_name('lesson_catalog.json')).read_text(encoding='utf-8'))


def tiny_network():
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    x=torch.tensor([[-2.,-1.],[-1.,-2.],[-2.,1.],[1.,-2.],[2.,1.],[1.,2.],[2.,-1.],[-1.,2.]])
    y=(x.sum(dim=-1)>0).long()
    model=nn.Sequential(nn.Linear(2,4),nn.Tanh(),nn.Linear(4,2))
    optimizer=torch.optim.SGD(model.parameters(),lr=0.2)
    initial=[p.detach().clone() for p in model.parameters()]
    before=float(nn.functional.cross_entropy(model(x),y).detach())
    logs=[]
    for epoch in range(30):
        optimizer.zero_grad()
        logits=model(x)
        loss=nn.functional.cross_entropy(logits,y)
        loss.backward()
        optimizer.step()
        if epoch in (0,9,19,29):logs.append({'epoch':epoch+1,'loss':float(loss.detach())})
    model.eval()
    with torch.no_grad():
        after=float(nn.functional.cross_entropy(model(x),y))
        predictions=model(x).argmax(dim=-1)
    return {'网络输出形状':list(model(x).shape),'训练前loss':before,'训练后loss':after,
            '参数最大变化':max(float((p.detach()-old).abs().max()) for p,old in zip(model.parameters(),initial)),
            '训练日志':logs,'真实标签':y.tolist(),'预测类别':predictions.tolist(),
            '说明':'真实运行2→4→2的小网络，依次清梯度、前向、损失、反传、更新。8个教学样本的表现不代表泛化能力。'}


def basic_tensors():
    values=torch.arange(24.).reshape(2,3,4)
    x=torch.tensor(2.,requires_grad=True)
    y=x*x+3*x+1
    y.backward()
    return {'张量形状':list(values.shape),'重塑后':list(values.reshape(6,4).shape),
            '矩阵乘法':(torch.tensor([[1.,2.,3.]])@torch.ones(3,2)).tolist(),
            '自动微分':{'x':x.item(),'y':y.item(),'dy_dx':x.grad.item()},
            '解释':'backward只计算梯度，x仍为2；再次求导需要重新计算y以建立新计算图。'}


def run_lesson(number, *, artifact_dir=None):
    if isinstance(number,bool) or not isinstance(number,int) or not 1<=number<=26:
        raise ValueError('课程编号应为1至26的整数')
    folder=Path(artifact_dir or ROOT/'artifacts');folder.mkdir(parents=True,exist_ok=True)
    artifacts=[]
    if number==2: observations=basic_tensors()
    elif number==3: observations=tiny_network()
    else:
        core_number={1:2,4:1}.get(number,number)
        experiment=Experiment(folder)
        observations=EXPERIMENTS[core_number-1](experiment)
        artifacts=experiment.artifacts
        observations.pop('选修', None)
    result={'lesson':number,'title':CATALOG[number-1]['title'],'seed':SEED,
            'execution':'本地CPU补充实验（不是原书完整规模训练）','observations':observations,
            'artifacts':artifacts+[str(folder/f'lesson_{number:02d}.json')]}
    (folder/f'lesson_{number:02d}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return result


def main():
    parser=argparse.ArgumentParser(description='与原有26课对应的连续实验')
    parser.add_argument('lesson',type=int,choices=range(1,27))
    parser.add_argument('--artifact-dir')
    args=parser.parse_args()
    print(json.dumps(run_lesson(args.lesson,artifact_dir=args.artifact_dir),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
